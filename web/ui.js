export const byId = (id) => document.getElementById(id);
export const escape = (value) =>
  String(value ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );

export const icon = (name) => {
  const paths = {
    bus: '<rect x="5" y="3" width="14" height="16" rx="4"/><path d="M5 12h14M9 7h6M8 19v2m8-2v2M9 15h.1m5.9 0h.1"/>',
    moon: '<path d="M20 14A9 9 0 0 1 10 4a8 8 0 1 0 10 10Z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
    locate:
      '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>',
    expand: '<path d="M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6"/>',
    star: '<path d="m12 3 2.9 5.7 6.2 1-4.5 4.4 1.1 6.3-5.7-3-5.7 3 1.1-6.3-4.5-4.4 6.2-1Z"/>',
  };
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${paths[name]}</svg>`;
};

export function table(headers, rows) {
  return `<div class="table-scroll" tabindex="0" role="region" aria-label="Tabla de ${escape(headers[0])}"><table><thead><tr>${headers.map((h) => `<th scope="col">${escape(h)}</th>`).join('')}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${escape(cell)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

export const stats = (values) =>
  `<div class="stats">${Object.entries(values)
    .map(
      ([name, value]) =>
        `<div class="stat panel"><small>${escape(name)}</small><strong>${escape(value)}</strong></div>`,
    )
    .join('')}</div>`;

export function options(items, key = 'id', label = 'name') {
  return items
    .map((item) => `<option value="${escape(item[key])}">${escape(item[label])}</option>`)
    .join('');
}

export function read(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem('movicaldas.' + key)) ?? fallback;
  } catch {
    return fallback;
  }
}
export function save(key, value) {
  try {
    localStorage.setItem('movicaldas.' + key, JSON.stringify(value));
  } catch {
    byId('status').textContent = 'Esta preferencia solo estará disponible durante la sesión.';
  }
}

export function theme(choice) {
  const dark =
    choice === 'dark' ||
    (choice === 'system' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  byId('theme').innerHTML = icon(dark ? 'sun' : 'moon');
  byId('theme').setAttribute('aria-label', dark ? 'Usar tema claro' : 'Usar tema oscuro');
}

export function download(name, data, type) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([data], { type }));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
}
