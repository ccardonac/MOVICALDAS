"""Recorre Pages y FastAPI con un navegador y una base temporal aislada.

Desde la raíz, con el paquete instalado o PYTHONPATH=src, ejecuta
python tests/e2e/browser.py --browser chromium. Las teselas se bloquean para
verificar la degradación controlada y evitar carga en infraestructura de terceros.
"""

import argparse
import json
import secrets
import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from playwright.sync_api import Browser, Page, expect, sync_playwright
from sqlalchemy.orm import Session

from movicaldas.bootstrap import create_admin, seed_catalog
from movicaldas.main import create_app
from movicaldas.shared.config import Settings


class QuietHandler(SimpleHTTPRequestHandler):
    """Evita mezclar solicitudes estáticas con los resultados del escenario."""

    def log_message(self, format: str, *args: object) -> None:
        pass


@contextmanager
def local_servers(password: str) -> Iterator[tuple[str, str]]:
    """Inicia dos orígenes de bucle local y aísla la base de la instalación."""
    handler = partial(QuietHandler, directory="web")
    with TemporaryDirectory() as tmp, socket.socket() as sock, ThreadingHTTPServer(
        ("127.0.0.1", 0), handler
    ) as files:
        sock.bind(("127.0.0.1", 0))
        origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
        app = create_app(Settings(
            database_url=f"sqlite:///{Path(tmp).as_posix()}/test.db",
            environment="test", public_origin=origin,
        ))
        server = uvicorn.Server(
            uvicorn.Config(app, log_level="error", timeout_keep_alive=1, timeout_graceful_shutdown=5)
        )
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        threading.Thread(target=files.serve_forever, daemon=True).start()
        try:
            start = time.monotonic()
            while not server.started:
                if time.monotonic() - start > 20 or not worker.is_alive():
                    raise RuntimeError("Falló el arranque de FastAPI.")
                time.sleep(0.05)
            with Session(app.state.engine) as db:
                seed_catalog(db)
                create_admin(db, "admin@example.org", "Admin de pruebas", password)
            yield f"http://127.0.0.1:{files.server_port}/", origin + "/"
        finally:
            server.should_exit = True
            # Windows exige que el servidor libere el archivo SQLite antes de
            # que TemporaryDirectory pueda retirar los datos de esta prueba.
            worker.join(25)
            if worker.is_alive():
                raise RuntimeError("El servidor no finalizó en el tiempo esperado.")
            app.state.engine.dispose()
            files.shutdown()


def tab(page: Page, name: str) -> None:
    """Verifica que la navegación muestre una sola sección."""
    page.click(f'nav a[href="#{name}"]')
    expect(page.locator("#" + name)).to_be_visible()
    expect(page.locator(".view:visible")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), name


def demonstration(page: Page, url: str) -> None:
    """Valida movimiento, teclado, pérdida de señal y descarga con consentimiento."""
    page.goto(url)
    expect(page.locator("#vehicles .vehicle").first).to_be_visible()
    expect(page.locator("#account")).to_be_hidden()
    expect(page.locator("#nearby")).to_contain_text("Cartografía parcial")
    page.keyboard.press("Tab")
    expect(page.locator(".skip")).to_be_focused()
    old = page.locator("#clock").inner_text()
    expect(page.locator("#clock")).not_to_have_text(old)
    page.click("#pause")
    page.click("#favorite")
    page.click("#in")
    expect(page.locator("#way")).to_contain_text("Terminal Norte → Parque")
    page.click("#theme")
    page.reload()
    expect(page.locator("#favorite")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.click("#locate")
    page.click('[value="cancel"]')
    expect(page.locator("#location-prompt")).to_be_hidden()
    page.click("#locate")
    page.click('[value="allow"]')
    expect(page.locator("#nearby")).to_contain_text("en línea recta")
    page.click("#clear-location")
    for width in (320, 390, 768, 1366):
        page.set_viewport_size({"width": width, "height": 840})
        for name in ("mapa", "empresa", "conductor", "analisis", "validacion", "rutas"):
            tab(page, name)
    page.check("#favorites-only")
    expect(page.locator(".route-result")).to_have_count(1)
    page.fill("#origin", "terminal")
    page.fill("#destination", "hospital")
    page.click("#search .primary")
    page.click(".route-result button")
    expect(page.locator("#in")).to_have_attribute("aria-pressed", "true")
    tab(page, "conductor")
    page.click("#begin")
    page.click("#lose")
    expect(page.locator("#driver-state")).to_contain_text("vencido")
    tab(page, "empresa")
    expect(page.locator("#business")).to_contain_text("Señal interrumpida")
    tab(page, "conductor")
    page.click("#lose")
    page.click("#end")
    tab(page, "analisis")
    page.select_option("#metric", "trips")
    page.click('[data-hour="7"]')
    expect(page.locator("#bar-info")).to_contain_text("7:00 · Viajes")
    tab(page, "validacion")
    for name, value in (("intent", "Sí"), ("ease", "4"), ("utility", "5")):
        page.select_option(f'[name="{name}"]', value)
    assert not page.locator("#survey").evaluate("form=>form.checkValidity()")
    page.check('[name="review"]')
    page.check('[name="consent"]')
    with page.expect_download() as item:
        page.click("#survey .primary")
    assert json.loads(item.value.path().read_text(encoding="utf8"))["answers"]["consent"]


def offline_reload(page: Page) -> None:
    """Verifica que la caché de consulta admita enlaces con fragmentos de sección."""
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    tab(page, "mapa")
    page.reload()
    expect(page.locator("#eta strong")).to_be_visible()
    page.context.set_offline(True)
    try:
        for view in ("mapa", "rutas", "analisis"):
            tab(page, view)
            page.reload(wait_until="domcontentloaded")
            expect(page.locator("#" + view)).to_be_visible()
    finally:
        page.context.set_offline(False)


def login(page: Page, username: str, password: str) -> None:
    """Identifica una cuenta en el servidor efímero."""
    page.fill("#login [name=email]", username+"@example.org")
    page.fill("#login [name=password]", password)
    page.click("#login button")
    expect(page.locator("#profile")).to_be_visible()


def connected(page: Page, url: str, password: str) -> None:
    """Prueba los cambios de rol y el consentimiento puntual de GPS."""
    page.goto(url)
    expect(page.locator("#clock")).to_contain_text("WebSocket", timeout=12000)
    page.click("#account")
    page.fill("#register [name=name]", "Persona de prueba")
    page.fill("#register [name=email]", "passenger@example.org")
    page.fill("#register [name=password]", password)
    page.check("#register [name=consent]")
    page.click("#register button")
    expect(page.locator("#profile")).to_be_visible()
    page.fill("#profile [name=name]", "Prueba móvil")
    page.click("#profile button")
    expect(page.locator("#cuenta [role=status]")).to_contain_text("guardados")
    tab(page, "mapa")
    page.click("#favorite")
    expect(page.locator("#favorite")).to_have_attribute("aria-pressed", "true")
    page.reload()
    expect(page.locator("#favorite")).to_have_attribute("aria-pressed", "true")
    page.click("#account")
    page.click("#logout")
    login(page, "admin", password)
    tab(page, "admin")
    page.select_option("#collection", "users")
    option = page.locator("#record option", has_text="passenger@example.org")
    expect(option).to_have_count(1)
    page.select_option("#record", option.get_attribute("value"))
    page.select_option("#edit-record [name=role]", "driver")
    page.select_option("#edit-record [name=operator_id]", index=1)
    page.click("#edit-record .primary")
    expect(page.locator("#status")).to_contain_text("guardado")
    page.select_option("#collection", "assignments")
    for name in ("driver_id", "route_id", "vehicle_id"):
        page.select_option(f"#edit-record [name={name}]", index=1)
    page.click("#edit-record .primary")
    expect(page.locator("#admin table")).to_contain_text("Sí")
    page.click("#account")
    page.click("#logout")
    login(page, "passenger", password)
    tab(page, "conductor")
    page.click("#dispatch button")
    page.check("#share input")
    page.click("#share button")
    expect(page.locator("#driver-work [role=status]").first).to_contain_text("enviada")
    page.click("#withdraw")
    expect(page.locator("#driver-work [role=status]").first).to_contain_text("retirada")
    page.fill("#incident textarea", "Desvío de prueba")
    page.click("#incident button")
    expect(page.locator("#driver-work [role=status]").last).to_contain_text("revisión")
    page.click("#finish")
    expect(page.locator("#dispatch")).to_be_visible()


def run(browser: Browser) -> None:
    """Mantiene los permisos de geolocalización dentro del navegador de pruebas."""
    password = secrets.token_urlsafe(24)
    with local_servers(password) as (demo_url, api_url):
        errors: list[str] = []
        page = browser.new_page(
            permissions=["geolocation"], geolocation={"latitude":6.0917, "longitude":-75.636},
            locale="es-CO", color_scheme="light", reduced_motion="reduce",
        )
        page.set_default_timeout(9000)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("https://tile.openstreetmap.org/**", lambda route: route.abort())
        try:
            demonstration(page, demo_url)
            print("OK demo, teclado, cuatro anchos, GPS ficticio, señal, analítica y validación")
            if browser.browser_type.name == "chromium":
                offline_reload(page)
                print("OK recarga sin red de mapa, rutas y análisis")
            connected(page, api_url, password)
            assert not errors, errors
            print("OK WebSocket, pasajero, favoritos, administración, conductor y revocación")
        except Exception:
            print("Vista", page.url, "Errores de página", errors)
            print(page.locator('[role=status]:visible').all_inner_texts())
            raise
        finally:
            page.goto("about:blank")
            page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=["chromium","firefox","chrome","msedge"],
                        default="chromium")
    engine = parser.parse_args().browser
    with sync_playwright() as playwright:
        browser = (playwright.firefox.launch() if engine=="firefox" else
                   playwright.chromium.launch(channel=None if engine=="chromium" else engine))
        print(engine, browser.version)
        try:
            run(browser)
        finally:
            browser.close()
