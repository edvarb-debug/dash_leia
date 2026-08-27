const state = {
  photos: [],
  scan: null,
};

const el = (id) => document.getElementById(id);

function scanByFilename() {
  const map = {};
  if (state.scan) {
    for (const p of state.scan.photos) map[p.filename] = p;
  }
  return map;
}

function render() {
  const grid = el('grid');
  grid.innerHTML = '';
  const scanMap = scanByFilename();

  if (state.photos.length === 0) {
    grid.innerHTML = '<p class="empty">Nenhuma foto ainda. Envie fotos acima.</p>';
    updateDeleteButton();
    return;
  }

  for (const filename of state.photos) {
    const info = scanMap[filename];
    const badges = [];
    if (info?.is_blurry) badges.push('<span class="badge blur">Desfocada</span>');
    if (info && info.duplicate_group !== null && info.duplicate_group !== undefined) {
      badges.push(
        info.is_duplicate_best
          ? '<span class="badge keep">Melhor da duplicata</span>'
          : '<span class="badge dup">Duplicada</span>'
      );
    }

    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `
      <label class="thumb-wrap">
        <input type="checkbox" class="select-box" data-filename="${filename}" ${info?.recommended_delete ? 'checked' : ''}>
        <img src="/api/photos/${encodeURIComponent(filename)}/file" loading="lazy" alt="">
      </label>
      <div class="meta">
        <div class="badges">${badges.join('')}</div>
        ${info ? `<div class="score">nitidez: ${info.blur_score}</div>` : ''}
      </div>
    `;
    grid.appendChild(card);
  }

  updateDeleteButton();
}

function updateDeleteButton() {
  const count = document.querySelectorAll('.select-box:checked').length;
  const btn = el('delete-btn');
  btn.disabled = count === 0;
  btn.textContent = count > 0 ? `Excluir selecionadas (${count})` : 'Excluir selecionadas';
}

async function refreshPhotos() {
  const res = await fetch('/api/photos');
  const data = await res.json();
  state.photos = data.photos;
  state.scan = null;
  render();
}

document.addEventListener('change', (e) => {
  if (e.target.classList.contains('select-box')) updateDeleteButton();
});

el('upload-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const input = el('file-input');
  if (!input.files.length) return;

  const formData = new FormData();
  for (const file of input.files) formData.append('files', file);

  el('upload-status').textContent = 'Enviando...';
  const res = await fetch('/api/photos/upload', { method: 'POST', body: formData });
  const data = await res.json();
  el('upload-status').textContent =
    `${data.saved.length} foto(s) enviada(s).` + (data.errors.length ? ` ${data.errors.length} com erro.` : '');
  input.value = '';
  await refreshPhotos();
});

el('scan-btn').addEventListener('click', async () => {
  const threshold = parseFloat(el('blur-threshold').value) || 100;
  el('scan-status').textContent = 'Analisando...';
  const res = await fetch(`/api/photos/scan?blur_threshold=${threshold}`);
  state.scan = await res.json();
  const blurryCount = state.scan.photos.filter((p) => p.is_blurry).length;
  el('scan-status').textContent =
    `${blurryCount} desfocada(s), ${state.scan.duplicate_groups.length} grupo(s) de duplicadas.`;
  render();
});

el('delete-btn').addEventListener('click', async () => {
  const filenames = [...document.querySelectorAll('.select-box:checked')].map((b) => b.dataset.filename);
  if (filenames.length === 0) return;

  const confirmed = confirm(`Tem certeza que deseja apagar ${filenames.length} foto(s)? Essa ação não pode ser desfeita.`);
  if (!confirmed) return;

  const res = await fetch('/api/photos/delete', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filenames }),
  });
  const data = await res.json();
  if (data.errors.length) alert(`Não foi possível apagar ${data.errors.length} foto(s).`);
  await refreshPhotos();
});

refreshPhotos();
