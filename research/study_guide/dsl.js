// Content DSL: each helper returns a plain block object; build_guide.js renders them.
module.exports = {
  h1: (t) => ({ type: 'h1', t }),
  h2: (t) => ({ type: 'h2', t }),
  h3: (t) => ({ type: 'h3', t }),
  p: (t) => ({ type: 'p', t }),
  bul: (items) => ({ type: 'bul', items }),
  num: (items) => ({ type: 'num', items }),
  code: (lines) => ({ type: 'code', lines }),
  // kind: say (green, what to speak), def (blue, definition/idea), warn (amber, honesty/caution), q (grey, question)
  box: (kind, title, lines) => ({ type: 'box', kind, title, lines }),
  table: (header, rows, widths, opts) => ({ type: 'table', header, rows, widths, opts: opts || {} }),
  pb: () => ({ type: 'pb' }),
  raw: (fn) => ({ type: 'raw', fn }),
};
