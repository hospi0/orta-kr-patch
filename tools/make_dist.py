# -*- coding: utf-8 -*-
r"""배포 묶음 (2026-12-16 v0.91) — 원본 ISO 통째 xdelta + HDD 캐시 동기화 + readme(CP949)
  dist/<NAME>/ : <NAME>.xdelta · xdelta.exe · hddsync.py · orta_kr_cache.patch.gz · readme.txt · 한글패치_적용.bat → dist/<NAME>.zip
  순서: build_all.py --apply → isopatch.py <원본> <OUT> → python tools/make_dist.py
  검증: 원본 → xdelta → md5 = 설치본 md5. readme «패치md5» = 결과 이미지 md5(xdelta 파일 md5 아님, 끝에서 기계 확인).
  버전은 하스피에게 물어서 정한다(전역 규칙)."""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

VER = 'v0.91'                                    # 12-16 하스피 «0.91»
XDELTA = r'C:\claude\utils\xdelta.exe'
SRC = r'D:\hospi\My Documents\한글패치\xbox\xbox\Panzer Dragoon Orta (USA).iso'      # 원본(읽기만)
SRC_NAME = 'Panzer Dragoon Orta (USA).xiso.iso'                                       # 배포에서 부르는 원본 이름(v0.9 와 같게)
OUT = r'F:\hospi\roms\xbox roms\Panzer Dragoon Orta (K).xiso.iso'                     # isopatch 결과 = 설치본
NAME = 'PanzerDragoonOrta_KR_' + VER
TITLE = '팬저 드라군 오르타 (Xbox 북미판) 한글 패치 ' + VER

README = """{src} 에 패치하시면 됩니다.

원본md5 : {o}
패치md5 : {d}

입니다


{title}
{line}

[ 적용 방법 ]

  1) 원본 ISO 를 이 폴더에 복사(이름: {src})
  2) 한글패치_적용.bat 실행 → 이름 끝에 [KR] 이 붙은 파일이 만들어집니다

  직접 적용:
    xdelta.exe -d -s "{src}" "{name}.xdelta" "결과 파일"
  (Delta Patcher 같은 xdelta3 GUI 도구로 적용해도 됩니다. 원본이 다르면 xdelta 가 적용을 거부합니다.)

  원본 크기 {size:,} B · 결과도 같은 크기입니다(원본 파일 배치를 그대로 두고 제자리에만 씁니다).


[ 언어·지역 설정 ]

  본체·에뮬레이터의 언어·지역과 상관없이 한글이 나옵니다.
  (한글은 일본어 자리에 얹었고, 실행 파일이 언제나 일본어 쪽을 고르도록 고쳤습니다)


[ 이미 오르타를 돌린 적이 있는 HDD - 캐시 동기화 ]

  이 게임은 폰트와 대사 파일을 Xbox 하드디스크 캐시에 복사해 두고 거기서 읽습니다.
  예전 판(원본·v0.9)으로 돌린 적이 있으면 인게임 대사·튜토리얼이 예전 글자로 나옵니다.

  · xemu : 에뮬을 끄고  python hddsync.py "xbox_hdd.qcow2 경로" --write
           (--write 를 빼면 검사만 합니다. 크기가 같은 자리만, 원본과 SHA1 이 같은 자리만 덮어씁니다)
  · 하드가 폴더인 에뮬(xbased 등) : 하드 폴더의 Partition4(캐시) 안 오르타 파일을 지우면
           다음 실행 때 패치된 ISO 에서 다시 만들어집니다.
  · 깨끗한 HDD 면 아무것도 안 해도 됩니다.


[ v0.91 바뀐 점 ]

  - 본체·에뮬 언어/지역 설정 없이 한글 표시 (default.xbe 수정)
  - 이름 표기 통일: 오르타 / 드래곤메어 / 아바드메어 / 엣지 / 록온 / 공성생물 / 안티프로그램 등
  - 빠진 줄바꿈 복원(두 사람 대사가 한 줄로 붙던 곳 등), 붙은 띄어쓰기 복원, 문장부호 뒤 공백 정리


[ 알려진 점 ]

  - 타이틀 로고 등 그림으로 구워진 글자는 원문 그대로입니다.
  - 판도라의 상자(도감)는 폰트 칸이 빠듯해 일부 표현을 다듬었습니다(뜻은 그대로입니다).
  - 예전 버전의 세이브스테이트는 쓰지 말고 게임 안 세이브로 이어 하세요.
"""
BAT = r"""@echo off
chcp 949 >nul
set "XD=%~dp0xdelta.exe"
set OK=0
if exist "%~dp0{src}" (
  "%XD%" -d -f -s "%~dp0{src}" "%~dp0{patch}" "%~dp0{kout}"
  if errorlevel 1 (
    echo   [오류] 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else (
    echo   완료: "{kout}"
    set OK=1
  )
)
if "%OK%"=="0" echo   [오류] 원본 ISO "{src}" 를 이 폴더에 넣어 주세요 - readme 참고.
pause
"""


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest().upper()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(d)
    patch = NAME + '.xdelta'; pp = os.path.join(d, patch)
    subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', SRC, OUT, pp], check=True)
    chk = os.path.join(os.environ.get('TEMP', d), '_orta_check.iso')
    subprocess.run([XDELTA, '-d', '-f', '-s', SRC, pp, chk], check=True)
    o, want, got = md5(SRC), md5(OUT), md5(chk)
    os.remove(chk)
    assert got == want, ('패치 적용 결과가 설치본과 다름', got, want)
    print('원본md5 %s → 패치md5 %s · %s %d B' % (o, want, patch, os.path.getsize(pp)), flush=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'mkcachepatch.py'), os.path.join(d, 'orta_kr_cache.patch.gz')], check=True)
    shutil.copy2(os.path.join(HERE, 'hddsync.py'), os.path.join(d, 'hddsync.py'))
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    readme = README.format(src=SRC_NAME, o=o, d=want, title=TITLE, line='=' * 60, name=NAME, size=os.path.getsize(SRC))
    assert ('패치md5 : ' + want) in readme and md5(pp) not in readme
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    kout = SRC_NAME[:-4] + ' [KR].iso'
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(BAT.format(src=SRC_NAME, patch=patch, kout=kout).replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)): zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)): print('  %-44s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
