#!/usr/bin/env python3
"""给已有声的代码动画加同首帧片名和获取演示。输入应已经完成回画。"""
import json,tempfile,shutil,subprocess as sp,sys,argparse,os
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--title',required=True)
    p.add_argument('--title-at',nargs=2,type=int,default=[800,136])
    p.add_argument('--author');p.add_argument('--repo');p.add_argument('--chrome')
    p.add_argument('--no-credit',action='store_true')
    p.add_argument('--fps',type=int,choices=[24,25,30,50,60],default=30)
    p.add_argument('--width',type=int,choices=[960,1280,1600,1920],default=1920)
    a=p.parse_args();a.video=a.video.resolve();a.output=a.output.resolve()
    if a.video==a.output or a.output.suffix.lower()!='.mp4':p.error("输出应为独立的 mp4 文件")
    here=Path(__file__).resolve().parent
    a.output.parent.mkdir(exist_ok=True,parents=True)
    def ff(*items):
        sp.run(['ffmpeg','-v','error','-y',*map(str,items)],check=True)
    def probe(path):
        return json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=duration,codec_type,width,height','-of','json',path]))['streams']
    streams=probe(a.video);v=next(s for s in streams if s['codec_type']=='video')
    if not any(s['codec_type']=='audio' for s in streams):p.error("输入需含配乐或静音音轨")
    if abs(v['width']/v['height']-16/9)>.01:p.error("请在原动画内先给竖画补纸色边缘，使用 16:9 放映画幅")
    with tempfile.TemporaryDirectory(dir=a.output.parent)as d:
        o=Path(d)
        ff('-i',a.video,'-frames:v',1,o/'first.png')
        (o/'title.json').write_text(json.dumps({'titleAt':a.title_at,'layers':[{'id':'frame','d':'M0 0H1600V900H0Z'}]}))
        pack=[sys.executable,here/'pack.py','--scene',o/'title.json','--photo',o/'first.png','--title',a.title,'--out',o/'show.html']
        if a.author:pack+=['--author',a.author]
        if a.repo:pack+=['--repo',a.repo]
        sp.run(pack,check=True)
        parts=['opening'] if a.no_credit else ['opening','credit']
        for kind in parts:
            sp.run([sys.executable,here/'render.py',o/'show.html',o/(kind+'.mp4'),'--part',kind,'--width',str(a.width),'--fps',str(a.fps)]+(['--chrome',a.chrome] if a.chrome else []),check=True)
        clips=[o/'opening.mp4',a.video]+([] if a.no_credit else [o/'credit.mp4'])
        filters=[];ins=[]
        for j,clip in enumerate(clips):
            length=float(next(s for s in probe(clip) if s['codec_type']=='video')['duration'])
            dur=round(length*a.fps)/a.fps
            filters.append(f'[{j}:v]scale={a.width}:-2:flags=lanczos,format=yuv420p,setsar=1,fps={a.fps},setpts=PTS-STARTPTS[v{j}]')
            end=f',afade=t=out:st={dur-.45:.6f}:d=0.45' if j==0 else ''
            filters.append(f'[{j}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={dur:.7f}{end},asetpts=PTS-STARTPTS[a{j}]')
            ins+=['-i',clip]
        filters.append(''.join(f'[v{i}][a{i}]'for i in range(len(clips)))+f'concat=n={len(clips)}:v=1:a=1[v][a]')
        ff(*ins,'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-threads',6,'-preset','veryfast','-crf',16,'-c:a','aac','-b:a','224k','-movflags','+faststart',o/'film.mp4')
        os.replace(o/'film.mp4',a.output)
        print(a.output)
if __name__=='__main__':main()
