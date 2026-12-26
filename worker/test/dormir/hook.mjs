export async function resolve(s, c, n) {
  if (s === 'cloudflare:workers') return { url: 'data:text/javascript,export class DurableObject{constructor(ctx,env){this.ctx=ctx;this.env=env}}', shortCircuit: true };
  if (/^\.\.?\//.test(s) && !/\.\w+$/.test(s)) return n(s + '.ts', c);
  return n(s, c);
}
