/* JavaScript evaluated ahead of every page script (script_injector.cpp,
 * inject()): x5Guard's diagnostics reporter, one per script. A script asks
 * for its own with
 *   var diag = (globalThis.__aniketosDiag || <a no-op>)('HomeScript');
 * diag(what, ok, detail) reports one shape the script looked for, once per
 * app start, as "ANIKETOS:diag|<component>|<what>|<1|0>|<detail>", which
 * the native side hands to X5Guard::Diag::Note. A shape reported missing
 * and found later is reported again as found; nothing else repeats, so a
 * call per render costs a lookup. Detail: ASCII, at most 120 characters,
 * never the user's data. diag.summary(required, optional[, what]), at a
 * fixed moment: each required shape not found yet is a miss, the optional
 * ones (modules an app loads on demand) are only listed, under `what`
 * ('summary' by default).
 *
 * Kept to plain ES5, ASCII only. */
R"JS((function () {
  if (typeof globalThis.__aniketosDiag === 'function') return;
  globalThis.__aniketosDiag = function (component) {
    var seen = {};
    var diag = function (what, ok, detail) {
      var v = ok ? 1 : 0;
      if (seen[what] === 1 || seen[what] === v) return;
      seen[what] = v;
      try {
        console.log('ANIKETOS:diag|' + component + '|' + what + '|' + v + '|' +
                    String(detail === undefined ? '' : detail)
                        .replace(/[^ -~]/g, '?').slice(0, 120));
      } catch (e) {}
    };
    diag.summary = function (required, optional, what) {
      try {
        var missing = [], later = [], i;
        for (i = 0; i < required.length; i++)
          if (seen[required[i]] !== 1) {
            diag(required[i], false, 'not found in the first seconds');
            missing.push(required[i]);
          }
        for (i = 0; optional && i < optional.length; i++)
          if (seen[optional[i]] !== 1) later.push(optional[i]);
        diag(what || 'summary', !missing.length,
             (missing.length ? 'missing: ' + missing.join(',')
                             : 'all ' + required.length + ' found') +
             (later.length ? '; not loaded yet: ' + later.join(',') : ''));
      } catch (e) {}
    };
    return diag;
  };
})();)JS"
