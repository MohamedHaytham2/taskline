(function () {
  var state = { view: null, lang: 'en', dragId: null };
  var AR = { rect: '' };

  var T = {
    en: { refused: 'That card cannot start yet', because: 'comes first', moved: 'Moved', doneMsg: 'Done', undone: 'Back on the board', ready: 'Ready', blocked: 'blocked by', min: 'min', empty: 'Nothing here yet.' },
    ar: { refused: 'الكارت ده مش هينفع يبدأ دلوقتي', because: 'لازم يتعمل الأول', moved: 'اتنقل', doneMsg: 'خلص', undone: 'رجع للوحة', ready: 'جاهز', blocked: 'متوقف على', min: 'دقيقة', empty: 'مفيش حاجة هنا.' }
  };

  function t(key) { return T[state.lang][key]; }

  function i18n() {
    document.documentElement.lang = state.lang;
    document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
    var attr = state.lang === 'ar' ? 'data-ar' : 'data-en';
    [].forEach.call(document.querySelectorAll('[data-en]'), function (el) {
      el.textContent = el.getAttribute(attr);
    });
    document.querySelectorAll('.lang button').forEach(function (b) {
      b.classList.toggle('on', b.dataset.lang === state.lang);
    });
    if (state.view) render();
  }

  function toast(html, ms) {
    var el = document.getElementById('toast');
    el.innerHTML = html;
    el.hidden = false;
    clearTimeout(el._t);
    el._t = setTimeout(function () { el.hidden = true; }, ms || 4200);
  }

  function cardEl(task) {
    var el = document.createElement('article');
    el.className = 'card' + (task.done ? ' done' : '') + (task.blockers.length && !task.done ? ' blocked' : '');
    el.draggable = true;
    el.dataset.id = task.id;
    var title = document.createElement('div');
    title.className = 'title';
    title.textContent = task.title;
    el.appendChild(title);

    var meta = document.createElement('div');
    meta.className = 'meta';
    var left = document.createElement('span');
    left.textContent = task.minutes + ' ' + t('min');
    meta.appendChild(left);

    var right = document.createElement('label');
    right.className = 'donebox';
    var box = document.createElement('input');
    box.type = 'checkbox';
    box.checked = task.done;
    box.addEventListener('change', function () { act(task.id, 'done', { done: box.checked }); });
    right.appendChild(box);
    meta.appendChild(right);
    el.appendChild(meta);

    if (task.blockers.length && !task.done) {
      var who = document.createElement('div');
      who.className = 'meta';
      var tag = document.createElement('span');
      tag.className = 'who';
      var em = document.createElement('em');
      em.textContent = t('blocked') + ': ' + task.blockers.slice(0, 2).join(', ') + (task.blockers.length > 2 ? ' +' + (task.blockers.length - 2) : '');
      tag.appendChild(em);
      who.appendChild(tag);
      el.appendChild(who);
    }

    el.addEventListener('dragstart', function (e) {
      state.dragId = task.id;
      el.classList.add('dragging');
      e.dataTransfer.setData('text/plain', task.id);
      e.dataTransfer.effectAllowed = 'move';
    });
    el.addEventListener('dragend', function () { el.classList.remove('dragging'); });
    return el;
  }

  function render() {
    var v = state.view;
    ['now', 'next', 'later'].forEach(function (lane) {
      var drop = document.getElementById('d-' + lane);
      drop.innerHTML = '';
      var items = v.lanes[lane] || [];
      document.getElementById('c-' + lane).textContent = items.length;
      if (!items.length) {
        var p = document.createElement('p');
        p.className = 'empty';
        p.textContent = t('empty');
        drop.appendChild(p);
      }
      items.forEach(function (task) { drop.appendChild(cardEl(task)); });
    });

    var ready = document.getElementById('ready');
    ready.innerHTML = '';
    if (!v.ready.length) {
      var li = document.createElement('li');
      li.textContent = '—';
      ready.appendChild(li);
    }
    v.ready.forEach(function (task) {
      var li = document.createElement('li');
      var name = document.createElement('b');
      name.textContent = task.title;
      var mins = document.createElement('span');
      mins.textContent = task.minutes + ' ' + t('min');
      li.appendChild(name);
      li.appendChild(mins);
      ready.appendChild(li);
    });

    document.getElementById('left').textContent = v.left_minutes;
    document.getElementById('chain').textContent = v.critical_minutes;
    document.getElementById('prog').textContent = v.done + ' / ' + v.total;
  }

  function act(id, action, extra) {
    var body = Object.assign({ id: id, action: action }, extra || {});
    fetch('/api/act', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        state.view = res.view;
        if (res.refused) {
          var el = document.querySelector('.card[data-id="' + id + '"]');
          if (el) { el.classList.add('locked'); setTimeout(function () { el.classList.remove('locked'); }, 320); }
          var name = '';
          Object.keys(state.view.lanes).forEach(function (k) {
            state.view.lanes[k].forEach(function (x) { if (x.id === id) name = x.title; });
          });
          toast('<b>' + t('refused') + ':</b> ' + name + ' — ' + res.blockers.slice(0, 3).join(', ') + ' ' + t('because'));
        } else if (action === 'done') {
          toast(t('doneMsg'));
        }
        render();
      });
  }

  function load(seed) {
    fetch('/api/board' + (seed ? '?seed=' + seed : ''))
      .then(function (r) { return r.json(); })
      .then(function (v) { state.view = v; render(); });
  }

  ['now', 'next', 'later'].forEach(function (lane) {
    var drop = document.getElementById('d-' + lane);
    drop.addEventListener('dragover', function (e) { e.preventDefault(); drop.classList.add('over'); });
    drop.addEventListener('dragleave', function () { drop.classList.remove('over'); });
    drop.addEventListener('drop', function (e) {
      e.preventDefault();
      drop.classList.remove('over');
      var id = state.dragId || e.dataTransfer.getData('text/plain');
      if (id) act(id, 'move', { lane: lane });
    });
  });

  document.querySelectorAll('.lang button').forEach(function (b) {
    b.addEventListener('click', function () { state.lang = b.dataset.lang; i18n(); });
  });
  document.getElementById('shuffle').addEventListener('click', function () {
    load(1 + Math.floor(Math.random() * 400));
  });

  fetch('/api/results').then(function (r) { return r.json(); }).then(function (res) {
    if (res && res.mean_order_ms !== undefined) {
      var el = document.createElement('p');
      el.className = 'empty';
      el.setAttribute('data-en', 'Two hundred boards, ' + res.boards_where_size_order_breaks_a_dependency + ' of them broken by sorting on size; this order broke ' + res.order_violations_scheduler + '.');
      el.setAttribute('data-ar', 'مئتين لوحة، ' + res.boards_where_size_order_breaks_a_dependency + ' منهم اتكسروا بالترتيب حسب الحجم؛ الترتيب ده ما كسرش ولا واحد.');
      el.textContent = el.getAttribute('data-en');
      document.querySelector('.rail').appendChild(el);
    }
  });

  i18n();
  load(3);
})();
