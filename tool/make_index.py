import subprocess, glob, os, html
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rows = []
for f in sorted(glob.glob('out/p*.mp4')):
    if not os.path.exists(f[:-4] + '.vtt'): continue
    n = os.path.basename(f)[1:3]
    t = open(f'scripts/p{n}.txt').read().split('\n')[0].replace('TITLE:', '').strip()
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)
    rows.append((f, t, d))
items = ''.join(f'<li><a href="#" data-src="{f}">{html.escape(t)}</a> <span>{d/60:.0f} min</span></li>' for f, t, d in rows)
open('index.html', 'w').write(f'''<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>36-225 final - video walkthroughs</title>
<style>body{{font-family:-apple-system,sans-serif;margin:20px;background:#fff;color:#222;display:flex;flex-wrap:wrap;gap:20px}}
video{{width:min(70vw,1100px)}} @media(max-width:800px){{video{{width:100%}}}} ol{{line-height:1.7}} a{{color:#0b3d91}} a.on{{color:#c2410c;font-weight:bold}} span{{color:#888;font-size:.85em}}</style>
<div><h2>36-225 final: practice problems, explained</h2><video id=v controls playsinline></video>
<p>Speed: <button onclick="v.playbackRate=1">1x</button> <button onclick="v.playbackRate=1.25">1.25x</button> <button onclick="v.playbackRate=1.5">1.5x</button> · CC button turns captions on/off · the next video starts on its own</p></div>
<ol>{items}</ol>
<script>const L=[...document.querySelectorAll('ol a')];function play(i,go){{L.forEach(a=>a.classList.remove('on'));L[i].classList.add('on');const r=v.playbackRate;v.innerHTML='<track kind=captions srclang=en label=English default src="'+L[i].dataset.src.replace('.mp4','.vtt')+'">';v.src=L[i].dataset.src;v.textTracks[0]&&(v.textTracks[0].mode='showing');v.playbackRate=r;if(go)v.play()}}
L.forEach((a,i)=>a.onclick=e=>{{e.preventDefault();play(i,true)}});v.onended=()=>{{const i=L.findIndex(a=>a.classList.contains('on'));if(i<L.length-1)play(i+1,true)}};play(0,false)</script>''')
print('index ok', len(rows))
