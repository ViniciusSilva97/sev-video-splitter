import os,sys,shutil,hashlib,subprocess as sp,re,tempfile,urllib.request,zipfile
from pathlib import Path
BASE=Path(__file__).resolve().parent
URL='https://files.pythonhosted.org/packages/d9/07/73b19acba7237928a8199c5526d9370b842bf51db457c4cbe835d7d2b9cd/imageio_ffmpeg-0.8.2-py3-none-win_amd64.whl'
def motor():
    exe=BASE/'motor'/'ffmpeg.exe'
    if exe.exists():return str(exe)
    exe.parent.mkdir(parents=True, exist_ok=True)
    print('Preparando FFmpeg (39 MB). Aguarde...')
    with tempfile.TemporaryDirectory(dir=BASE) as tmp:
        wheel=Path(tmp)/'pacote.zip'
        urllib.request.urlretrieve(URL,wheel)
        if hashlib.sha256(wheel.read_bytes()).hexdigest()!='c5d528e1daa9c17c71d7a600c31e1a0983ca739a20dd014159b2b7431b0b1ea7':
            raise ValueError('Download incompleto ou diferente do esperado.')
        with zipfile.ZipFile(wheel) as z:
            path=z.extract('imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe',tmp)
            os.replace(path,exe)
    return str(exe)
def escolher():
    script="""Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$d = New-Object System.Windows.Forms.OpenFileDialog
$d.Title = 'SEV Games | Escolha a live'
$d.Filter = 'Videos|*.mp4;*.mkv;*.mov;*.webm;*.ts'
if ($d.ShowDialog() -eq 'OK') { [Console]::Write($d.FileName) }"""
    return sp.check_output(['powershell.exe','-NoProfile','-STA','-Command',script],encoding='utf-8')
def dividir(src,ff,limite=450000000):
    info=sp.run([ff,'-hide_banner','-i',str(src)],stderr=sp.PIPE).stderr.decode(errors='replace')
    m=re.search(r'Duration: (\d+):(\d+):([\d.]+)',info)
    if not m:raise ValueError('Não consegui ler a duração. Confira se a gravação terminou.')
    dur=int(m[1])*3600+int(m[2])*60+float(m[3])
    size=src.stat().st_size
    if shutil.disk_usage(src.parent).free<size*1.08:raise ValueError('Libere espaço no disco para uma cópia da live.')
    tempo=max(1,dur*limite*.94/size)
    with tempfile.TemporaryDirectory(dir=src.parent,prefix='SEV_temp_') as work:
        for tentativa in range(10):
            print(f'Dividindo sem recomprimir | intervalo alvo {tempo:.1f} s',flush=True)
            cmd=[ff,'-hide_banner','-nostdin','-loglevel','error','-stats','-i',str(src),'-map','0:V:0','-map','0:a:0?','-c','copy','-f','segment','-segment_time',str(tempo),'-segment_start_number','1','-reset_timestamps','1','-segment_format_options','movflags=+faststart','SEV-%04d.mp4']
            if sp.call(cmd,cwd=work):raise ValueError('Falha no FFmpeg. Confira o espaço livre e a compatibilidade com MP4.')
            partes=sorted(Path(work).glob('*.mp4'))
            maior=max(p.stat().st_size for p in partes)
            if maior<=limite:break
            for p in partes:p.unlink()
            if tempo<=1:raise ValueError('Intervalo entre quadros-chave muito grande.')
            tempo=max(1,tempo*limite*.94/maior)
            print('Ajustando os cortes para respeitar o limite.')
        else:raise ValueError('Não foi possível respeitar o limite sem recomprimir.')
        dest=Path(tempfile.mkdtemp(prefix='SEV_Partes_',dir=src.parent))
        for p in partes:
            print(p.name,round(p.stat().st_size/1e6,2),'MB')
            p.rename(dest/p.name)
        return dest
if __name__=='__main__':
    try:
        print('SEV GAMES   |   Divisor de lives   |   450 MB')
        nome=sys.argv[1] if len(sys.argv)>1 else escolher()
        if nome:
            pasta=dividir(Path(nome).resolve(),motor())
            print('Concluído!',pasta)
            os.startfile(str(pasta))
    except Exception as e:
        print('Erro:',e)
        sys.exit(1)
