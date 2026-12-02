/* Library gate for /documentos/.
 *
 * Goal: know who signed in and who downloaded each report.
 *
 * It reuses the visitor register of BI-MAP (Firebase project bajio-map):
 *   - Sign-in with Google only, so each account has a verified email.
 *   - The visitor writes only their own document leads/{uid}. The existing
 *     rule in bajio-map/firestore.rules accepts these keys and no others:
 *     uid, email, name, company, jobTitle, phone, address, interest,
 *     consent, source, createdAt, updatedAt.
 *   - A new lead sends an email to BV (leads-trigger). Admins see the list
 *     in BI-MAP leads.html.
 *   - Since BI-MAP PR 516: each request is ALSO its own document in
 *     libraryRequests/{auto id} (create only). Each document starts one
 *     email at once. If that write is refused (rules not yet published),
 *     the page falls back to leads/{uid} as before, so no request is lost.
 *
 * Delivery of the PDF (delivery type A, decided 2026-11-28):
 *   BV sends the file by email after the lead notification arrives.
 *   The page does not serve the PDF.
 *
 * The page is a veil, not a lock. The lock is the server rules.
 */
(function () {
  'use strict';

  var CFG = {
    apiKey: 'AIzaSyAiLt6Fz8dKIOj7mmGdrlhnjdQn83p1aV4',
    authDomain: 'bajio-map.firebaseapp.com',
    projectId: 'bajio-map',
    messagingSenderId: '719215843866',
    appId: '1:719215843866:web:cb8134115173b119174fa3'
  };
  var SOURCE = 'bajio-occidente';
  var TERMS_VERSION = 'v1.0-2026-11-29';
  var CONTACT = 'german@bajioinvest.com';

  // Page language (es, en, de, ja). The /en/, /de/ and /ja/ pages are built
  // from the Spanish page and load this same file, so the user messages live here.
  var LANG = (document.documentElement.lang || 'es').slice(0, 2).toLowerCase();
  var I18N = {
    es: { subj: 'Solicitud: ', lib: ' (Biblioteca BAJÍO-OCCIDENTE 2030)', byMail: 'Solicítelo por correo',
          noLoad: 'No se pudo cargar el inicio de sesión.', noLogin: 'No se pudo iniciar sesión',
          need: 'Nombre, institución y aceptación de términos son necesarios.', saving: 'Guardando…',
          noSave: 'No se pudo guardar el registro', session: 'Sesión: ',
          doneCom: 'Gracias. Registramos su solicitud de licencia comercial y le escribiremos a ',
          done1: 'Registro guardado. Le enviaremos un enlace de descarga a ', done2: '. Suele llegar en unos minutos; si no, en un plazo de 2 días hábiles. El enlace vale 7 días.',
          edPick: null },
    en: { subj: 'Request: ', lib: ' (BAJÍO-OCCIDENTE 2030 Library)', byMail: 'Request it by email',
          noLoad: 'Sign-in could not be loaded.', noLogin: 'Sign-in failed',
          need: 'Name, institution and acceptance of the terms are required.', saving: 'Saving…',
          noSave: 'The registration could not be saved', session: 'Signed in: ',
          doneCom: 'Thank you. We have recorded your commercial licence request and will write to ',
          done1: 'Registration saved. We will email a download link to ', done2: '. It usually arrives within minutes, or else within 2 business days. The link is valid for 7 days.',
          edPick: 'English' },
    de: { subj: 'Anfrage: ', lib: ' (Bibliothek BAJÍO-OCCIDENTE 2030)', byMail: 'Per E-Mail anfragen',
          noLoad: 'Die Anmeldung konnte nicht geladen werden.', noLogin: 'Anmeldung fehlgeschlagen',
          need: 'Name, Institution und die Annahme der Bedingungen sind erforderlich.', saving: 'Wird gespeichert…',
          noSave: 'Die Registrierung konnte nicht gespeichert werden', session: 'Angemeldet: ',
          doneCom: 'Vielen Dank. Wir haben Ihre Anfrage für eine kommerzielle Lizenz erfasst und schreiben Ihnen an ',
          done1: 'Registrierung gespeichert. Wir senden einen Download-Link an ', done2: '. Er kommt meist in wenigen Minuten, sonst innerhalb von 2 Werktagen. Der Link gilt 7 Tage.',
          edPick: 'Deutsch' },
    ja: { subj: '資料請求：', lib: '（BAJÍO-OCCIDENTE 2030 ライブラリー）', byMail: 'メールで請求する',
          noLoad: 'ログイン機能を読み込めませんでした。', noLogin: 'ログインできませんでした',
          need: '氏名、所属機関、利用規約への同意が必要です。', saving: '保存しています…',
          noSave: '登録を保存できませんでした', session: 'ログイン中：',
          doneCom: 'ありがとうございます。商用ライセンスのお問い合わせを受け付けました。ご連絡先：',
          done1: '登録が完了しました。ダウンロード用リンクを次のアドレスへお送りします：', done2: '。通常は数分以内、遅くとも2営業日以内に届きます。リンクの有効期間は7日間です。',
          edPick: '日本語' }
  };
  var T = I18N[LANG] || I18N.es;

  var gate = document.getElementById('gate');
  var stepIn = document.getElementById('g-step-in');
  var stepForm = document.getElementById('g-step-form');
  var stepDone = document.getElementById('g-step-done');
  var msg = document.getElementById('g-msg');
  var current = null;   // { id, title, button }
  var ready = typeof firebase !== 'undefined';

  if (ready) {
    try { firebase.app(); } catch (e) { firebase.initializeApp(CFG); }
  }

  function show(step) {
    [stepIn, stepForm, stepDone].forEach(function (el) { el.hidden = el !== step; });
    msg.textContent = '';
  }

  function mailFallback() {
    return 'mailto:' + CONTACT + '?subject=' +
      encodeURIComponent(T.subj + (current ? current.title : '') + T.lib);
  }

  function fail(text) {
    msg.innerHTML = text + ' <a href="' + mailFallback() + '">' + T.byMail + '</a>.';
  }

  function open(btn) {
    current = { id: btn.getAttribute('data-doc'), title: btn.getAttribute('data-title'), button: btn };
    var eds = [], keys = [];
    try { eds = JSON.parse(btn.getAttribute('data-ed') || '[]'); } catch (e) { eds = []; }
    // Stable edition keys (es, de, es-resumen…): the same on every language
    // page, so BI-MAP can find the PDF. The label stays for the visitor.
    try { keys = JSON.parse(btn.getAttribute('data-ed-key') || '[]'); } catch (e) { keys = []; }
    var sel = document.getElementById('g-ed');
    sel.innerHTML = '';
    eds.forEach(function (ed, i) { var o = document.createElement('option'); o.textContent = ed; o.value = ed; if (keys.length === eds.length) o.setAttribute('data-key', keys[i]); sel.appendChild(o); });
    // Preselect the edition in the page language when the study has one.
    if (T.edPick) { for (var i = 0; i < eds.length; i++) { if (eds[i].indexOf(T.edPick) !== -1) { sel.selectedIndex = i; break; } } }
    document.getElementById('g-ed-wrap').hidden = eds.length < 2;
    document.getElementById('gate-doc').textContent = current.title;
    // Paid-only studies (data-uso="comercial") open with commercial use selected.
    if (btn.getAttribute('data-uso') === 'comercial') document.getElementById('g-use').value = 'comercial';
    var user = ready && firebase.auth().currentUser;
    if (user) { fillForm(user); show(stepForm); } else { show(stepIn); }
    gate.classList.add('open');
    var first = gate.querySelector('button:not([hidden]), input');
    if (first) first.focus();
  }

  function close() {
    gate.classList.remove('open');
    if (current && current.button) current.button.focus();
  }

  function fillForm(user) {
    document.getElementById('g-who').textContent = T.session + (user.email || '');
    var name = document.getElementById('g-name');
    if (!name.value && user.displayName) name.value = user.displayName;
  }

  function signIn() {
    if (!ready) { fail(T.noLoad); return; }
    firebase.auth().signInWithPopup(new firebase.auth.GoogleAuthProvider())
      .then(function (r) { fillForm(r.user); show(stepForm); })
      .catch(function (e) {
        // Show the full provider error: it is often the full diagnosis.
        fail(T.noLogin + ' (' + (e.code || e.message) + ').');
      });
  }

  function val(id) { return (document.getElementById(id).value || '').trim(); }

  // Studies this browser already requested for this account, newest first.
  // Storage can be blocked (private mode); then only the current request is sent.
  function historyKey(uid) { return 'bv-biblioteca-solicitudes:' + uid; }
  function readHistory(uid) {
    try {
      var v = JSON.parse(window.localStorage.getItem(historyKey(uid)) || '[]');
      return Array.isArray(v) ? v.filter(function (x) { return typeof x === 'string'; }) : [];
    } catch (e) { return []; }
  }
  function writeHistory(uid, list) {
    try { window.localStorage.setItem(historyKey(uid), JSON.stringify(list.slice(0, 20))); } catch (e) { /* storage blocked */ }
  }

  function register(ev) {
    ev.preventDefault();
    var user = firebase.auth().currentUser;
    if (!user) { show(stepIn); return; }
    if (!val('g-name') || !val('g-company') || !document.getElementById('g-terms').checked) {
      msg.textContent = T.need;
      return;
    }
    var use = val('g-use');
    var news = document.getElementById('g-news').checked ? 'si' : 'no';
    // One string in `interest`, because the rule allows no new keys.
    // Each person has ONE record (leads/{uid}) and a new request replaces it.
    // The BI-MAP notifier emails a repeat request only from its hourly check,
    // so two requests in the same hour used to leave only the last one.
    // "previas:" carries the studies this browser already requested, so every
    // email lists all of them. The rule caps `interest` at 500 characters.
    var thisReq = current.id + (val('g-ed') ? ' (' + val('g-ed') + ')' : '');
    var history = readHistory(user.uid).filter(function (h) { return h !== thisReq; });
    var base = ['doc:' + current.id, 'ed:' + val('g-ed'), 'uso:' + use, 'novedades:' + news,
      'terminos:' + TERMS_VERSION, 'lang:' + LANG];
    var previas = history.slice();
    var interest = base.join(' | ');
    while (previas.length) {
      var withPrev = base.concat(['previas:' + previas.join(', ')]).join(' | ');
      if (withPrev.length <= 500) { interest = withPrev; break; }
      previas.pop();
    }
    var now = firebase.firestore.FieldValue.serverTimestamp();
    document.getElementById('g-save').disabled = true;
    msg.textContent = T.saving;
    var db = firebase.firestore();
    // 1. One document per request: one email per request, with no delay.
    //    The keys must match the BI-MAP rule for libraryRequests exactly.
    var req = {
      uid: user.uid,
      email: user.email || '',
      name: val('g-name').slice(0, 120),
      company: val('g-company').slice(0, 160),
      doc: current.id,
      edition: edKey().slice(0, 80),
      use: use === 'comercial' ? 'comercial' : 'no_comercial',
      news: news === 'si',
      terms: TERMS_VERSION,
      lang: LANG,
      source: SOURCE,
      consent: true,
      createdAt: now
    };
    if (val('g-title')) req.jobTitle = val('g-title').slice(0, 120);
    db.collection('libraryRequests').add(req).then(function () {
      return 'request';
    }, function (e) {
      // 2. Fallback: the old single record. Only when the server refuses the
      //    new collection; any other error goes to the visitor.
      if (e && e.code !== 'permission-denied') throw e;
      return saveLead();
    }).then(function (how) {
      writeHistory(user.uid, [thisReq].concat(history));
      if (window.va) window.va('event', { name: 'biblioteca_registro', doc: current.id, uso: use, via: how });
      return download(use);
    }).catch(function (e) {
      fail(T.noSave + ' (' + (e.code || e.message) + ').');
    }).then(function () {
      document.getElementById('g-save').disabled = false;
    });

    function saveLead() {
      return db.collection('leads').doc(user.uid).set({
      uid: user.uid,
      email: user.email || '',
      name: val('g-name'),
      company: val('g-company'),
      jobTitle: val('g-title'),
      interest: interest,
      consent: true,
      source: SOURCE,
      createdAt: now,
      updatedAt: now
      }, { merge: true }).then(function () { return 'lead'; });
    }
  }

  // The stable key of the chosen edition; the label when the page has no key.
  function edKey() {
    var sel = document.getElementById('g-ed');
    var o = sel.options[sel.selectedIndex];
    return (o && o.getAttribute('data-key')) || val('g-ed');
  }

  function download(use) {
    var email = firebase.auth().currentUser.email;
    var done = document.getElementById('g-done-msg');
    done.textContent = use === 'comercial'
      ? T.doneCom + email + (LANG === 'ja' ? '' : '.')
      : T.done1 + email + T.done2;
    show(stepDone);
    return Promise.resolve();
  }

  // Short links (/estudios/<name>) redirect to ?solicitar=<docId>. Open the
  // request form for that study, so a QR code leads straight to the form.
  function openFromLink() {
    var id = new URLSearchParams(window.location.search).get('solicitar');
    if (!id) return;
    var btn = document.querySelector('.doc-btn[data-doc="' + id.replace(/[^a-z0-9-]/g, '') + '"]');
    if (!btn) return;
    var card = document.getElementById(btn.getAttribute('data-doc'));
    if (card) card.scrollIntoView({ block: 'center' });
    if (window.va) window.va('event', { name: 'biblioteca_enlace_corto', doc: btn.getAttribute('data-doc') });
    open(btn);
    // Links from the licences page (?uso=comercial) preselect commercial use.
    if (new URLSearchParams(window.location.search).get('uso') === 'comercial') {
      document.getElementById('g-use').value = 'comercial';
    }
  }

  // Each study has its own page (/estudios/<id>/, built by tools/estudios/build.py).
  // The card title links to it, so visitors and search engines find that page.
  var base = LANG === 'es' ? '/' : '/' + LANG + '/';
  document.querySelectorAll('article.doc[id] > h3').forEach(function (h) {
    if (h.querySelector('a')) return;
    var a = document.createElement('a');
    a.href = base + 'estudios/' + h.parentNode.id + '/';
    a.style.textDecoration = 'none';
    while (h.firstChild) a.appendChild(h.firstChild);
    h.appendChild(a);
  });

  document.querySelectorAll('.doc-btn').forEach(function (b) {
    b.addEventListener('click', function () { open(b); });
  });
  document.getElementById('g-signin').addEventListener('click', signIn);
  stepForm.addEventListener('submit', register);
  gate.querySelectorAll('.g-close').forEach(function (b) { b.addEventListener('click', close); });
  gate.addEventListener('click', function (e) { if (e.target === gate) close(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && gate.classList.contains('open')) close();
  });
  openFromLink();
})();
