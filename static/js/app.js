(() => {
  const qs = (selector, scope = document) => scope.querySelector(selector);
  const qsa = (selector, scope = document) => [...scope.querySelectorAll(selector)];

  const input = qs('#medicamentoInput');
  const box = qs('#suggestions');
  const form = qs('#searchForm');
  const clear = qs('#clearSearch');
  const chips = qsa('.med-chip');
  const tabs = qsa('.category-tab');

  if (input && form && box) {
    const choose = (value) => {
      input.value = value;
      box.hidden = true;
      form.submit();
    };

    chips.forEach(chip => chip.addEventListener('click', () => choose(chip.dataset.med)));

    clear?.addEventListener('click', () => {
      input.value = '';
      input.focus({ preventScroll: true });
      box.hidden = true;
    });

    let timer;
    input.addEventListener('input', () => {
      clearTimeout(timer);
      const q = input.value.trim();
      if (q.length < 1) {
        box.hidden = true;
        return;
      }

      timer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/medicamentos?q=${encodeURIComponent(q)}`);
          const items = await res.json();
          box.replaceChildren();

          items.forEach(item => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'suggestion-item';

            const icon = document.createElement('span');
            icon.className = 'suggestion-icon';
            icon.innerHTML = '<svg><use href="#i-pill"></use></svg>';

            const copy = document.createElement('span');
            const strong = document.createElement('strong');
            const small = document.createElement('small');
            strong.textContent = item.nome;
            small.textContent = item.classe;
            copy.append(strong, small);

            const arrow = document.createElement('span');
            arrow.className = 'suggestion-arrow';
            arrow.innerHTML = '<svg><use href="#i-arrow-right"></use></svg>';

            btn.append(icon, copy, arrow);
            btn.addEventListener('click', () => choose(item.id));
            box.appendChild(btn);
          });

          box.hidden = items.length === 0;
        } catch (_) {
          box.hidden = true;
        }
      }, 120);
    });

    input.addEventListener('keydown', event => {
      if (event.key === 'Escape') box.hidden = true;
    });

    document.addEventListener('click', event => {
      if (!form.contains(event.target)) box.hidden = true;
    });
  }

  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      const category = tab.dataset.category;
      chips.forEach(chip => {
        const show = category === 'all' || chip.dataset.category === category;
        chip.hidden = !show;
      });
    });
  });

  qsa('.share-btn').forEach(button => {
    button.addEventListener('click', async () => {
      const title = button.dataset.shareTitle || document.title;
      const shareData = { title, text: title };
      try {
        if (navigator.share) {
          await navigator.share(shareData);
        } else if (navigator.clipboard) {
          await navigator.clipboard.writeText(window.location.href);
          button.classList.add('success-pulse');
          setTimeout(() => button.classList.remove('success-pulse'), 900);
        }
      } catch (_) {}
    });
  });

  qsa('details.accordion-card').forEach(item => {
    item.addEventListener('toggle', () => item.classList.toggle('is-open', item.open));
    item.classList.toggle('is-open', item.open);
  });
})();
