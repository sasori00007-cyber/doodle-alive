#!/usr/bin/env python3
"""将本 Skill 的单文件动画逐帧写成 MP4。可选依赖 playwright、可用的 Chrome 或 Chromium、ffmpeg。"""
import argparse,base64,tempfile,shutil,subprocess as sp,os,wave
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--width",type=int,choices=[960,1280,1600,1920],default=1920)
    parser.add_argument("--fps",type=int,choices=[24,25,30,50,60],default=30)
    parser.add_argument("--chrome",type=Path)
    parser.add_argument("--part",choices=["all","opening","credit"],default="all")
    args=parser.parse_args()
    if args.output.suffix.lower()!='.mp4':parser.error("请指定 mp4 文件")
    if not shutil.which("ffmpeg"):parser.error("缺少 FFmpeg，可直接用浏览器打开动画并点导出视频")
    from playwright.sync_api import sync_playwright
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as dr,sync_playwright() as runtime:
        p=Path(dr);wav=p/'score.wav'
        options=dict(headless=True)
        if args.chrome:options['executable_path']=str(args.chrome.resolve())
        elif not Path(runtime.chromium.executable_path).exists():
            candidate=shutil.which('google-chrome') or shutil.which('chromium') or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
            if Path(candidate).is_file():options["executable_path"]=candidate
        browser=runtime.chromium.launch(**options)
        ctx=browser.new_context(offline=True,service_workers="block")
        pg=ctx.new_page()
        pg.goto(args.film.resolve().as_uri());duration=pg.evaluate('window.ready')
        if not duration:raise ValueError("请传入 pack.py 生成的单文件短片")
        pg.evaluate("""w=>{let c=document.querySelector('#film');c.width=w;c.height=w*9/16;window.pcmBytes=new Uint8Array(stage.pcm().buffer)}""",args.width)
        if args.part!='all':
            start=pg.evaluate('stage.browser') if args.part=='credit' else 0
            duration=duration-start if args.part=='credit' else 2.8
            if duration<=0: raise ValueError('此片无获取演示')
            pg.evaluate("""([start,d])=>{let i=Math.round(start*stage.rate)*2;pcmBytes=pcmBytes.slice(i,i+Math.round(d*stage.rate)*2)}""",[start,duration])
        bytecount=pg.evaluate('pcmBytes.length')
        with wave.open(str(wav),'wb') as audio:
            audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(pg.evaluate("stage.rate"))
            for i in range(0,bytecount,524288):
                data=pg.evaluate("""i=>{let s='',b=pcmBytes.slice(i,i+524288);for(let k=0;k<b.length;k+=32768)s+=String.fromCharCode(...b.subarray(k,k+32768));return btoa(s)}""",i)
                audio.writeframesraw(base64.b64decode(data))
        fps=args.fps;n=round(fps*duration)
        print("渲染中",n,"帧",flush=True)
        ff=sp.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(fps),'-vcodec','mjpeg','-i','pipe:0','-i',str(wav),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','16','-preset','fast','-threads','6','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','160k','-movflags','+faststart',str(p/'clip.mp4')],stdin=sp.PIPE)
        try:
            for i in range(n):
                data=pg.evaluate("""([t,mode])=>{if(mode==='all')stage.draw(t);else stage.bookend(t,mode);return document.getElementById('film').toDataURL('image/jpeg',.97).split(',')[1]}""",[i/fps,args.part])
                ff.stdin.write(base64.b64decode(data))
                if i and i%(fps*10)==0:print(i//fps,"秒",flush=True)
        finally:
            ff.stdin.close();rc=ff.wait();browser.close()
        if rc:raise RuntimeError("FFmpeg 编码失败")
        os.replace(p/'clip.mp4',args.output)
        print(args.output)
if __name__=="__main__":main()
