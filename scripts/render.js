// 動画テンプレートを1コマずつ描いて書き出す。
// 確認用の静止画:  node scripts/render.js stills <作業フォルダ> <秒> [<秒> ...]      → out/stills/s_<秒>.png（編集後の時間）
// 本番（並列）:    node scripts/render.js video  <作業フォルダ> [並列数=4]            → out/video.mp4（音声込み）
// 1枚図解:        node scripts/render.js zukai  <zukai.json> <出力.png>
// 実行は NODE_PATH=$(npm root -g) を付ける（playwright はグローバルに入っている）
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const TPL = 'file://' + path.resolve(__dirname, '../templates/video/index.html');
const FPS = 30;

async function page(tl, opt = {}) {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await pg.goto(TPL);
  await pg.evaluate(([tl, opt]) => window.init(tl, opt), [tl, opt]);
  await pg.evaluate(() => document.fonts.ready);
  return [b, pg];
}
async function segment(tl, a, b, out) {
  const [br, pg] = await page(tl);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = a; i < b; i++) {
    await pg.evaluate(t => render(t), i / FPS);
    const buf = await pg.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((i - a) % 3000 === 0) console.log(`${path.basename(out)} ${i - a}/${b - a}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await br.close();
}
(async () => {
  const mode = process.argv[2];
  if (mode === 'zukai') {
    const z = JSON.parse(fs.readFileSync(process.argv[3]));
    const tl = { duration: 1, series: z.series || '', cues: [], chapters: [], cards: [{ ...z.card, s: -10, e: 1e9 }] };
    const [b, pg] = await page(tl, { still: true, eyebrow: z.eyebrow || '', title: z.title || '' });
    await pg.evaluate(() => render(5)); await pg.screenshot({ path: process.argv[4] }); await b.close();
    console.log('saved', process.argv[4]); return;
  }
  const work = path.resolve(process.argv[3]), outDir = path.join(work, 'out');
  const tl = JSON.parse(fs.readFileSync(path.join(outDir, 'timeline.json')));
  if (mode === 'stills') {
    fs.mkdirSync(path.join(outDir, 'stills'), { recursive: true });
    const [b, pg] = await page(tl);
    for (const t of process.argv.slice(4).map(Number)) {
      await pg.evaluate(t => render(t), t);
      await pg.screenshot({ path: path.join(outDir, 'stills', `s_${t}.png`) });
    }
    await b.close(); return;
  }
  if (mode === 'video') {
    const n = +(process.argv[4] || 4), N = Math.ceil(tl.duration * FPS), Q = Math.ceil(N / n);
    const parts = [];
    for (let i = 0; i < n; i++) parts.push(segment(tl, i * Q, Math.min(N, (i + 1) * Q), path.join(outDir, `seg${i}.mp4`)));
    await Promise.all(parts);
    fs.writeFileSync(path.join(outDir, 'list.txt'), [...Array(n).keys()].map(i => `file 'seg${i}.mp4'`).join('\n'));
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(outDir, 'list.txt'),
      '-i', path.join(outDir, 'audio.m4a'), '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart',
      path.join(outDir, 'video.mp4')]);
    for (let i = 0; i < n; i++) fs.unlinkSync(path.join(outDir, `seg${i}.mp4`));
    console.log('done', path.join(outDir, 'video.mp4'));
  }
})();
