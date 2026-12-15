const { applyCors, preflight, requireOwnOrigin } = require('./_cors');
const { applyRateLimit } = require('./_rateLimit');
const { askCoach } = require('./_ai');

function readJson(req, max = 200_000) {
  return new Promise((resolve, reject) => {
    if (req.body && typeof req.body === 'object') return resolve(req.body);
    let data = '', size = 0;
    req.on('data', c => {
      size += c.length;
      if (size > max) { reject(new Error('payload too large')); req.destroy(); return; }
      data += c;
    });
    req.on('end', () => { try { resolve(JSON.parse(data || '{}')); } catch (e) { reject(e); } });
    req.on('error', reject);
  });
}

module.exports = async (req, res) => {
  if (applyCors(req, res)) return;
  if (preflight(req, res)) return;
  if (requireOwnOrigin(req, res)) return;
  if (applyRateLimit(req, res)) return;
  if (req.method !== 'POST') { res.statusCode = 405; return res.end('method not allowed'); }

  let body;
  try { body = await readJson(req); }
  catch (e) { res.statusCode = 400; return res.end(JSON.stringify({ error: e.message })); }

  // 模型與長度一律由 _ai.js 決定，前端送來的 model、max_tokens 不採用
  const r = await askCoach(body || {});
  res.statusCode = r.status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.end(JSON.stringify(r.body));
};
