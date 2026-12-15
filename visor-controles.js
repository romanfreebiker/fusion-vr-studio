export function viewerMenu(bar, label, nodes, {symbol, note} = {}) {
  if (!nodes.length) return;
  const details = document.createElement('details');
  details.className = 'ek-viewer-menu';
  const trigger = document.createElement('summary');
  trigger.className = 'ek-control';
  trigger.setAttribute('aria-label', label);
  trigger.title = label;
  const text = document.createElement('span');
  text.className = 'ek-menu-label';
  text.textContent = label;
  const icon = document.createElement('span');
  icon.className = 'ek-menu-symbol';
  icon.setAttribute('aria-hidden', 'true');
  if (symbol === 'share') icon.classList.add('ek-menu-share');
  else icon.textContent = symbol;
  trigger.append(text, icon);
  const panel = document.createElement('div');
  panel.className = 'ek-viewer-menu-panel';
  panel.append(...nodes);
  if (note) {
    const message = document.createElement('p');
    message.className = 'ek-viewer-note';
    message.textContent = note;
    panel.append(message);
  }
  details.append(trigger, panel);
  bar.append(details);

  function positionPanel() {
    const bounds = trigger.getBoundingClientRect();
    const left = Math.max(8, Math.min(bounds.right - panel.offsetWidth, innerWidth - panel.offsetWidth - 8));
    panel.style.left = left + 'px';
    panel.style.setProperty('--ek-menu-top', bounds.bottom + 5 + 'px');
  }

  details.addEventListener('toggle', () => {
    if (!details.open) return;
    for (const other of bar.querySelectorAll('.ek-viewer-menu[open]')) {
      if (other !== details) other.open = false;
    }
    positionPanel();
  });
  window.addEventListener('resize', () => {
    if (details.open) positionPanel();
  });
  document.addEventListener('pointerdown', event => {
    if (details.open && !details.contains(event.target)) details.open = false;
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !details.open) return;
    details.open = false;
    trigger.focus({preventScroll: true});
  });
  panel.addEventListener('click', event => {
    if (!event.target.closest('button')) return;
    details.open = false;
    if (event.detail === 0) trigger.focus({preventScroll: true});
  });
}

export function setWalkButtonLabel(button, walking) {
  button.setAttribute('aria-pressed', String(walking));
  const label = walking ? 'Salir del recorrido' : 'Recorrer a pie';
  button.setAttribute('aria-label', label);
  button.title = label;
  button.textContent = button.classList.contains('ek-viewer-walk') ? (walking ? 'Órbita' : 'A pie') : label;
}
