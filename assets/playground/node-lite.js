/* ===== Code Playground: the few parts of Node.js that small programs about hashes, tokens and bytes use =====
   Buffer, and from node:crypto createHash, createHmac, timingSafeEqual, randomBytes, randomUUID, from node:zlib crc32.
   The Java runner uses BBNODE.hash and BBNODE.hmac for MessageDigest and Mac. Checked against Node.js itself. */
(() => {
  const G = typeof self !== 'undefined' ? self : globalThis;
  const enc = new TextEncoder(), dec = new TextDecoder();
  const rl = (x, n) => (x << n) | (x >>> (32 - n)), rr = (x, n) => (x >>> n) | (x << (32 - n));
  const K256 = [], H256 = [], K5 = [];
  (() => {
    const cut = x => ((x - Math.floor(x)) * 4294967296) | 0;
    for (let n = 2; K256.length < 64; n++) {
      let prime = true;
      for (let d = 2; d * d <= n; d++) if (n % d === 0) { prime = false; break; }
      if (prime) { if (H256.length < 8) H256.push(cut(Math.sqrt(n))); K256.push(cut(Math.cbrt(n))); }
    }
    for (let i = 0; i < 64; i++) K5.push(Math.floor(Math.abs(Math.sin(i + 1)) * 4294967296) | 0);
  })();
  /* the message, a 1 bit, zeros, and its length in bits */
  function blocks(msg, little) {
    const out = new Uint8Array((((msg.length + 8) >> 6) + 1) * 64), v = new DataView(out.buffer);
    out.set(msg); out[msg.length] = 128;
    const lo = (msg.length * 8) >>> 0, hi = Math.floor(msg.length / 536870912);
    v.setUint32(out.length - 8, little ? lo : hi, little); v.setUint32(out.length - 4, little ? hi : lo, little);
    return v;
  }
  function result(h, little) { const o = new Uint8Array(h.length * 4), v = new DataView(o.buffer); h.forEach((x, i) => v.setInt32(i * 4, x, little)); return o; }
  const S5 = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
  const ALG = {
    md5(msg) {
      const v = blocks(msg, true), h = [0x67452301, 0xefcdab89 | 0, 0x98badcfe | 0, 0x10325476];
      for (let p = 0; p < v.byteLength; p += 64) {
        let [a, b, c, d] = h;
        for (let i = 0; i < 64; i++) {
          const r = i >> 4;
          const f = r === 0 ? (b & c) | (~b & d) : r === 1 ? (d & b) | (~d & c) : r === 2 ? b ^ c ^ d : c ^ (b | ~d);
          const g = r === 0 ? i : r === 1 ? (5 * i + 1) & 15 : r === 2 ? (3 * i + 5) & 15 : (7 * i) & 15;
          const t = (a + f + K5[i] + v.getInt32(p + g * 4, true)) | 0;
          a = d; d = c; c = b; b = (b + rl(t, S5[r * 4 + (i & 3)])) | 0;
        }
        h[0] = (h[0] + a) | 0; h[1] = (h[1] + b) | 0; h[2] = (h[2] + c) | 0; h[3] = (h[3] + d) | 0;
      }
      return result(h, true);
    },
    sha1(msg) {
      const v = blocks(msg), h = [0x67452301, 0xefcdab89 | 0, 0x98badcfe | 0, 0x10325476, 0xc3d2e1f0 | 0], w = new Int32Array(80);
      for (let p = 0; p < v.byteLength; p += 64) {
        for (let i = 0; i < 80; i++) w[i] = i < 16 ? v.getInt32(p + i * 4) : rl(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
        let [a, b, c, d, e] = h;
        for (let i = 0; i < 80; i++) {
          const r = Math.floor(i / 20);
          const f = r === 0 ? (b & c) | (~b & d) : r === 2 ? (b & c) | (b & d) | (c & d) : b ^ c ^ d;
          const t = (rl(a, 5) + f + e + [0x5a827999, 0x6ed9eba1, 0x8f1bbcdc, 0xca62c1d6][r] + w[i]) | 0;
          e = d; d = c; c = rl(b, 30); b = a; a = t;
        }
        [a, b, c, d, e].forEach((x, i) => { h[i] = (h[i] + x) | 0; });
      }
      return result(h);
    },
    sha256(msg) {
      const v = blocks(msg), h = H256.slice(), w = new Int32Array(64);
      for (let p = 0; p < v.byteLength; p += 64) {
        for (let i = 0; i < 64; i++) {
          if (i < 16) { w[i] = v.getInt32(p + i * 4); continue; }
          const x = w[i - 15], y = w[i - 2];
          w[i] = (w[i - 16] + (rr(x, 7) ^ rr(x, 18) ^ (x >>> 3)) + w[i - 7] + (rr(y, 17) ^ rr(y, 19) ^ (y >>> 10))) | 0;
        }
        let [a, b, c, d, e, f, g, k] = h;
        for (let i = 0; i < 64; i++) {
          const t = (k + (rr(e, 6) ^ rr(e, 11) ^ rr(e, 25)) + ((e & f) ^ (~e & g)) + K256[i] + w[i]) | 0;
          const u = ((rr(a, 2) ^ rr(a, 13) ^ rr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
          k = g; g = f; f = e; e = (d + t) | 0; d = c; c = b; b = a; a = (t + u) | 0;
        }
        [a, b, c, d, e, f, g, k].forEach((x, i) => { h[i] = (h[i] + x) | 0; });
      }
      return result(h);
    }
  };
  const algo = n => { const k = String(n).toLowerCase().replace(/[-_]/g, '').replace(/^hmac/, ''); if (!ALG[k]) throw new Error(`The playground knows md5, sha1 and sha256, not ${n}`); return ALG[k]; };
  const bytes = (x, e) => typeof x === 'string' ? Buffer.from(x, e) : new Uint8Array(x.buffer ? x.buffer.slice(x.byteOffset, x.byteOffset + x.byteLength) : x);
  function hash(name, msg) { return algo(name)(msg); }
  function hmac(name, key, msg) {
    const f = algo(name);
    if (key.length > 64) key = f(key);
    const pad = b => { const o = new Uint8Array(64).fill(b); key.forEach((x, i) => { o[i] ^= x; }); return o; };
    const join = (a, b) => { const o = new Uint8Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
    return f(join(pad(0x5c), f(join(pad(0x36), msg))));
  }
  function crc32(x, start) {
    let c = ~(start || 0);
    for (const b of bytes(x)) { c ^= b; for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xEDB88320 : c >>> 1; }
    return ~c >>> 0;
  }

  class Buffer extends Uint8Array {
    static from(x, e) {
      if (typeof x !== 'string') { const a = Array.from(x.data && x.type === 'Buffer' ? x.data : x, n => n & 255), b = new Buffer(a.length); b.set(a); return b; }
      let a;
      if (e === 'hex') a = (x.match(/../g) || []).map(h => parseInt(h, 16));
      else if (e === 'base64' || e === 'base64url') a = Array.from(atob(x.replace(/-/g, '+').replace(/_/g, '/').replace(/=+$/, '')), c => c.charCodeAt(0));
      else if (e === 'latin1' || e === 'binary' || e === 'ascii') a = Array.from(x, c => c.charCodeAt(0) & 255);
      else a = enc.encode(x);
      const b = new Buffer(a.length); b.set(a); return b;
    }
    static alloc(n, fill) { const b = new Buffer(n); if (fill !== undefined) b.fill(fill); return b; }
    static isBuffer(x) { return x instanceof Buffer; }
    static byteLength(x, e) { return typeof x === 'string' ? Buffer.from(x, e).length : x.byteLength; }
    static concat(list) { const b = new Buffer(list.reduce((n, x) => n + x.length, 0)); let p = 0; for (const x of list) { b.set(x, p); p += x.length; } return b; }
    static compare(a, b) { for (let i = 0; i < Math.min(a.length, b.length); i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return Math.sign(a.length - b.length); }
    toString(e, from, to) {
      const v = from === undefined && to === undefined ? this : this.subarray(from, to);
      if (e === 'hex') return Array.from(v, n => n.toString(16).padStart(2, '0')).join('');
      if (e === 'latin1' || e === 'binary' || e === 'ascii') return Array.from(v, n => String.fromCharCode(n)).join('');
      if (e === 'base64' || e === 'base64url') { const s = btoa(Array.from(v, n => String.fromCharCode(n)).join('')); return e === 'base64' ? s : s.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
      return dec.decode(v);
    }
    toJSON() { return { type: 'Buffer', data: Array.from(this) }; }
    equals(b) { return Buffer.compare(this, b) === 0; }
    slice(a, b) { return this.subarray(a, b); }
    write(s, at) { const b = Buffer.from(s); this.set(b, at || 0); return b.length; }
    get $v() { return new DataView(this.buffer, this.byteOffset, this.byteLength); }
  }
  for (const [n, m, size, endian] of [['UInt8', 'Uint8', 1], ['Int8', 'Int8', 1], ['UInt16', 'Uint16', 2, 1], ['Int16', 'Int16', 2, 1], ['UInt32', 'Uint32', 4, 1], ['Int32', 'Int32', 4, 1], ['BigUInt64', 'BigUint64', 8, 1], ['BigInt64', 'BigInt64', 8, 1], ['Double', 'Float64', 8, 1], ['Float', 'Float32', 4, 1]]) {
    for (const e of endian ? ['BE', 'LE'] : ['']) {
      const add = (k, f) => Object.defineProperty(Buffer.prototype, k, { value: f, enumerable: false });
      const r = function (at) { return this.$v['get' + m](at || 0, e === 'LE'); }, w = function (x, at) { this.$v['set' + m](at || 0, x, e === 'LE'); return (at || 0) + size; };
      add('read' + n + e, r); add('write' + n + e, w);
      if (n.includes('UInt')) { add('read' + n.replace('UInt', 'Uint') + e, r); add('write' + n.replace('UInt', 'Uint') + e, w); }
    }
  }
  const digester = end => {
    const parts = [];
    return { update(x, e) { parts.push(bytes(x, e)); return this; }, digest(e) { const b = Buffer.from(end(Buffer.concat(parts))); return e ? b.toString(e) : b; } };
  };
  const crypto = {
    createHash: n => { algo(n); return digester(m => hash(n, m)); },
    createHmac: (n, key) => { algo(n); const k = bytes(key); return digester(m => hmac(n, k, m)); },
    timingSafeEqual(a, b) { if (a.length !== b.length) { const e = new RangeError('Input buffers must have the same byte length'); throw e; } let d = 0; for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i]; return d === 0; },
    randomBytes: n => { const b = new Buffer(n); G.crypto.getRandomValues(b); return b; },
    randomInt: (a, b) => { if (b === undefined) { b = a; a = 0; } return a + Math.floor(Math.random() * (b - a)); },
    randomUUID: () => { const b = crypto.randomBytes(16); b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128; return b.toString('hex').replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, '$1-$2-$3-$4-$5'); }
  };
  const MODULES = { crypto, zlib: { crc32 }, buffer: { Buffer }, timers: {}, perf_hooks: { performance: G.performance } };
  /* import { a, b as c } from "node:crypto";   becomes a line that asks the playground for the module */
  const IMPORT = /^([ \t]*)import\s+(?:(\{[^}]*\})|\*\s+as\s+(\w+)|(\w+))\s+from\s+(["'])((?:node:)?(\w+))\5;?/gm;
  G.BBNODE = {
    hash, hmac, Buffer, MODULES,
    has: code => ![...String(code).matchAll(/^\s*import\b[^;]*?["']([^"']+)["']/gm)].some(m => !MODULES[m[1].replace(/^node:/, '')]),
    imports: code => String(code).replace(IMPORT, (all, sp, names, star, def, q, full, mod) => MODULES[mod] ? `${sp}const ${names ? names.replace(/(\w+)\s+as\s+(\w+)/g, '$1: $2') : star || def} = require("${full}");` : all),
    require: m => MODULES[String(m).replace(/^node:/, '')]
  };
})();
