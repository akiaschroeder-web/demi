// Connection from the avatar to Demi's brain server (server/). The brain sends her reply as
// sentence-sized segments, each with the cues she tagged it with: emotions (nudge her mood and
// show on her face), gestures (a pose for a few seconds) and vocal sounds (laugh, sigh…, for
// the voice once it exists). Segments are spoken one after another so her face and hands move
// with the sentence they belong to. Protocol: server/README.md.

export class BrainLink {
  constructor({ beh, mood, model, onLine = () => {}, onStatus = () => {} }) {
    Object.assign(this, { beh, mood, model, onLine, onStatus });
    this.ws = null; this.queue = []; this.speaking = false; this.voice = true;
    this.replyText = '';
  }
  get connected() { return this.ws && this.ws.readyState === WebSocket.OPEN; }

  connect(url, person, token) {
    this.close();
    this.onStatus('connecting…');
    let ws;
    try { ws = this.ws = new WebSocket(url); } catch (e) { this.onStatus('bad address'); return; }
    ws.onopen = () => { this.onStatus('connected'); ws.send(JSON.stringify({ type: 'hello', device: 'avatar', person: person || null, token: token || null })); };
    ws.onclose = () => { if (this.ws === ws) { this.ws = null; this.onStatus('not connected'); } };
    ws.onerror = () => this.onStatus('could not connect');
    ws.onmessage = (e) => { try { this.handle(JSON.parse(e.data)); } catch (err) { console.warn('brain message', err); } };
  }
  close() { if (this.ws) { const w = this.ws; this.ws = null; w.close(); } }

  say(text) {
    if (!this.connected || !text.trim()) return false;
    this.interrupt();
    this.mood?.event('spoken_to');
    this.ws.send(JSON.stringify({ type: 'say', text }));
    this.onLine('you', text);
    return true;
  }
  // she stops talking when you talk over her
  interrupt() {
    if (this.speaking || this.queue.length) this.ws?.send(JSON.stringify({ type: 'interrupted' }));
    this.queue = []; this.speaking = false; this.beh.stopSpeaking();
  }
  event(name) { if (this.connected) this.ws.send(JSON.stringify({ type: 'event', name })); }

  handle(m) {
    if (m.type === 'welcome') this.onStatus(`connected as ${m.name || m.person} (${m.role}) · models: ${m.routes.join(', ') || 'none'}`);
    else if (m.type === 'mood') this.mood?.set(m.values);
    else if (m.type === 'reply_start') { this.replyText = ''; if (!this.speaking) this.beh.setState('processing'); }
    else if (m.type === 'segment') { this.queue.push(m); this.replyText += (this.replyText ? ' ' : '') + m.text; if (!this.speaking) this.next(); }
    else if (m.type === 'reply_end') { if (this.replyText) this.onLine('demi', this.replyText, m.route); if (!this.speaking && !this.queue.length && this.beh.state === 'processing') this.beh.setState('idle'); }
    else if (m.type === 'notice' || m.type === 'error') this.onLine('system', m.message);
  }

  next() {
    const seg = this.queue.shift();
    if (!seg) { this.speaking = false; return; }
    this.speaking = true;
    let gestured = false;
    for (const c of seg.cues || []) {
      if (c.kind === 'emotion') this.mood?.emote(c.name, c.intensity ?? 0.7);
      else if (c.kind === 'gesture') { const st = this.model?.gestures?.[c.name]; if (st) { this.beh.perform(st); gestured = true; } }
      // c.kind === 'vocal': for the voice model later; the text never contains it
    }
    if (!seg.text.trim()) { this.next(); return; }
    this.beh.speak(seg.text, { voice: this.voice, gestures: !gestured, onEnd: () => this.next() });
  }
}
