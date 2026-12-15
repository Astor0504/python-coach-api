const https = require('https');

// AI 教練只用 Groq 免費方案（沒綁信用卡的帳號）。不要改接付費 API：站長 2026-12-15 要求網站不得產生 AI 費用。
// 超過免費額度時 Groq 回 429，先換第二個模型，再不行就告訴使用者稍後再試。
const MODELS = ['openai/gpt-oss-120b', 'openai/gpt-oss-20b'];
// 免費方案每分鐘約 8K tokens，所以提示和對話都要限制長度
const MAX_SYSTEM = 4000, MAX_HISTORY = 2500, MAX_OUTPUT = 1500;

function trimHistory(messages) {
  const ok = messages.filter(m => m && (m.role === 'user' || m.role === 'assistant') && typeof m.content === 'string' && m.content.trim());
  const out = []; let left = MAX_HISTORY;
  for (let i = ok.length - 1; i >= 0 && left > 0; i--) {
    const content = ok[i].content.slice(0, left);
    if (out.length && content.length < ok[i].content.length) break;   // 舊訊息放不下就整則捨去
    out.unshift({ role: ok[i].role, content }); left -= content.length;
  }
  while (out.length && out[0].role !== 'user') out.shift();
  return out;
}

function callGroq(key, model, messages) {
  const payload = JSON.stringify({ model, messages, max_completion_tokens: MAX_OUTPUT, reasoning_effort: 'low', include_reasoning: false });
  return new Promise(resolve => {
    const req = https.request({
      hostname: 'api.groq.com', path: '/openai/v1/chat/completions', method: 'POST', timeout: 12000,
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${key}`, 'Content-Length': Buffer.byteLength(payload) }
    }, r => {
      const chunks = []; r.on('data', c => chunks.push(c));
      r.on('error', () => resolve({ status: 502 }));
      r.on('end', () => {
        let text = '';
        try { text = JSON.parse(Buffer.concat(chunks).toString('utf8')).choices[0].message.content || ''; } catch (e) { /* 留空，視為失敗 */ }
        resolve({ status: r.statusCode, text: text.trim() });
      });
    });
    req.on('timeout', () => req.destroy(new Error('timeout')));
    req.on('error', () => resolve({ status: 502 }));
    req.end(payload);
  });
}

// 回傳 { status, body }。成功時 body 維持 { content: [{ type, text }] }，前端不用改。
async function askCoach({ system, messages } = {}, key = process.env.GROQ_API_KEY || '') {
  if (!Array.isArray(messages) || !messages.length) return { status: 400, body: { error: 'messages required' } };
  if (!key) return { status: 503, body: { error: 'AI 教練目前暫停服務，課文和練習都可以照常使用。' } };
  const history = trimHistory(messages);
  if (!history.length) return { status: 400, body: { error: 'messages required' } };
  const full = (typeof system === 'string' && system.trim() ? [{ role: 'system', content: system.slice(0, MAX_SYSTEM) }] : []).concat(history);
  let limited = false;
  for (const model of MODELS) {
    const r = await callGroq(key, model, full);
    if (r.status === 200 && r.text) return { status: 200, body: { content: [{ type: 'text', text: r.text }] } };
    console.error('[ai]', model, r.status);   // 只記模型和狀態碼，不記提問內容
    if (r.status === 429) limited = true;
    if (r.status === 401 || r.status === 403) break;
  }
  return limited
    ? { status: 429, body: { error: '免費的提問次數暫時用完了，請過幾分鐘或明天再試。' } }
    : { status: 502, body: { error: 'AI 教練暫時無法回答，請稍後再試。' } };
}
module.exports = { askCoach, trimHistory };
