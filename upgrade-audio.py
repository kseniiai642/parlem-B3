"""Regenerate Parlem B3's 30 embedded tracks with Catalan neural voices.
Run from the repository root: python upgrade-audio.py
Requires edge-tts, ffmpeg and ffprobe. Outputs upgraded/parlem-b3.html.
"""
import asyncio, base64, json, subprocess, tempfile
from pathlib import Path
import edge_tts

SOURCE = Path('parlem-b3.html')
OUT = Path('upgraded/parlem-b3.html')
VOICES = ('ca-ES-JoanaNeural', 'ca-ES-EnricNeural')
OFFICIAL = 'https://www.cpnl.cat/media/upload/arxius/activitats/Ensenyament/Models%20proves/B3_modelweb_maig26_def.mp3'
MATERIALS = 'https://www.cpnl.cat/xarxa/cnlsabadell/cursos-de-catala/avaluacio-i-certificacio/'

async def speak(text, voice, path):
    for attempt in range(3):
        try:
            await asyncio.wait_for(edge_tts.Communicate(text, voice, rate='-5%').save(str(path)), 90)
            if path.stat().st_size < 1000:
                raise RuntimeError('Empty audio')
            subprocess.run(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=codec_name',str(path)],check=True,stdout=subprocess.DEVNULL)
            return
        except Exception:
            if attempt == 2: raise
            await asyncio.sleep(3*(attempt+1))

async def clip(text, start_voice):
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        parts = []
        for i, line in enumerate(s.strip() for s in text.split('|') if s.strip()):
            p = d / f'{i}.mp3'
            await speak(line, VOICES[(start_voice+i)%2], p)
            parts.append(p)
        if len(parts) == 1:
            audio = parts[0].read_bytes()
        else:
            # Decode each turn to the same PCM format and insert natural pauses.
            samples=[]
            for i, part in enumerate(parts):
                if i: samples.append(b'\x00' * (24000*2*350//1000))
                samples.append(subprocess.check_output(['ffmpeg','-v','error','-i',str(part),'-f','s16le','-ac','1','-ar','24000','pipe:1']))
            audio=subprocess.check_output(['ffmpeg','-v','error','-f','s16le','-ac','1','-ar','24000','-i','pipe:0','-codec:a','libmp3lame','-b:a','64k','-f','mp3','pipe:1'],input=b''.join(samples))
        return 'data:audio/mpeg;base64,'+base64.b64encode(audio).decode('ascii')

async def main():
    original=SOURCE.read_text(encoding='utf-8')
    start=original.index('const DATA=')+len('const DATA=')
    data, end=json.JSONDecoder().raw_decode(original[start:])
    count=0
    for mi, mock in enumerate(data):
        for group in ('locationAudio','detailAudio'):
            for i,item in enumerate(mock[group]):
                item['audio']=await clip(item['script'], (mi+i)%2)
                count+=1; print(f'{count}: {mock["name"]} {group} {i+1}',flush=True)
        mock['dialogueAudio']=await clip(mock['dialogue'],mi%2)
        count+=1; print(f'{count}: dialogue',flush=True)
        for i,item in enumerate(mock['speaking']):
            item[4]=await clip(item[2],(mi+i)%2)
            count+=1; print(f'{count}: speaking {i+1}',flush=True)
        mock['writing']['audio']=await clip(mock['writing']['model'],mi%2)
        count+=1; print(f'{count}: writing',flush=True)
    if count!=30: raise RuntimeError(f'Expected 30 tracks, generated {count}')
    result=original[:start]+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+original[start+end:]
    panel=f'''<div class="panel"><h3>Neural Catalan audio</h3><p>These original mock recordings use synthetic Catalan voices (Joana and Enric). Dialogues alternate speakers. For authentic exam listening, use the official CPNL recording with its own question booklet, not these mock questions.</p><p><a href="{OFFICIAL}" target="_blank" rel="noopener">Official B3 exam audio (MP3)</a> · <a href="{MATERIALS}" target="_blank" rel="noopener">Official exam booklet and answer key</a></p></div>'''
    target="function listening(){return section(5,"
    if target not in result: raise RuntimeError('Listening section not found')
    result=result.replace(target,"function listening(){return `"+panel+"`+section(5,",1)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(result,encoding='utf-8')
    print(f'Created {OUT} with {count} new tracks',flush=True)

if __name__=='__main__': asyncio.run(main())
