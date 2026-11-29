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
 *     in BI-MAP leads.html. No rule change is necessary for this step.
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
  var TERMS_VERSION = 'v0.1-2026-11-28';
  var CONTACT = 'german@bajioinvest.com';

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
      encodeURIComponent('Solicitud: ' + (current ? current.title : 'documento') +
        ' (Biblioteca BAJÍO-OCCIDENTE 2030)');
  }

  function fail(text) {
    msg.innerHTML = text + ' <a href="' + mailFallback() + '">Solicítelo por correo</a>.';
  }

  function open(btn) {
    current = { id: btn.getAttribute('data-doc'), title: btn.getAttribute('data-title'), button: btn };
    var eds = [];
    try { eds = JSON.parse(btn.getAttribute('data-ed') || '[]'); } catch (e) { eds = []; }
    var sel = document.getElementById('g-ed');
    sel.innerHTML = '';
    eds.forEach(function (ed) { var o = document.createElement('option'); o.textContent = ed; o.value = ed; sel.appendChild(o); });
    document.getElementById('g-ed-wrap').hidden = eds.length < 2;
    document.getElementById('gate-doc').textContent = current.title;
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
    document.getElementById('g-who').textContent = 'Sesión: ' + (user.email || '');
    var name = document.getElementById('g-name');
    if (!name.value && user.displayName) name.value = user.displayName;
  }

  function signIn() {
    if (!ready) { fail('No se pudo cargar el inicio de sesión.'); return; }
    firebase.auth().signInWithPopup(new firebase.auth.GoogleAuthProvider())
      .then(function (r) { fillForm(r.user); show(stepForm); })
      .catch(function (e) {
        // Show the full provider error: it is often the full diagnosis.
        fail('No se pudo iniciar sesión (' + (e.code || e.message) + ').');
      });
  }

  function val(id) { return (document.getElementById(id).value || '').trim(); }

  function register(ev) {
    ev.preventDefault();
    var user = firebase.auth().currentUser;
    if (!user) { show(stepIn); return; }
    if (!val('g-name') || !val('g-company') || !document.getElementById('g-terms').checked) {
      msg.textContent = 'Nombre, institución y aceptación de términos son necesarios.';
      return;
    }
    var use = val('g-use');
    var news = document.getElementById('g-news').checked ? 'si' : 'no';
    // One string in `interest`, because the rule allows no new keys.
    var interest = ['doc:' + current.id, 'ed:' + val('g-ed'), 'uso:' + use, 'novedades:' + news,
      'terminos:' + TERMS_VERSION].join(' | ');
    var now = firebase.firestore.FieldValue.serverTimestamp();
    document.getElementById('g-save').disabled = true;
    msg.textContent = 'Guardando…';
    firebase.firestore().collection('leads').doc(user.uid).set({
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
    }, { merge: true }).then(function () {
      if (window.va) window.va('event', { name: 'biblioteca_registro', doc: current.id, uso: use });
      return download(use);
    }).catch(function (e) {
      fail('No se pudo guardar el registro (' + (e.code || e.message) + ').');
    }).then(function () {
      document.getElementById('g-save').disabled = false;
    });
  }

  function download(use) {
    var email = firebase.auth().currentUser.email;
    var done = document.getElementById('g-done-msg');
    done.textContent = use === 'comercial'
      ? 'Gracias. Registramos su solicitud de licencia comercial y le escribiremos a ' + email + '.'
      : 'Registro guardado. Le enviaremos el documento a ' + email + ' en un plazo de 2 días hábiles.';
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
  }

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
