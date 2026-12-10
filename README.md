# Pretender

[Pretendard](https://github.com/orioncactus/pretendard) 1.3.9를 가공한 **비공식** 파생 폰트입니다.
가로 폭을 줄인 버전, 줄간격을 줄인 버전, 숫자가 항상 같은 폭으로 나오는 버전을 제공합니다.

> Pretender는 Pretendard 원작자와 관계없는 개인 파생본입니다. 문의는 원작이 아니라 이 저장소로 해 주세요.
>
> *Unofficial derivative of Pretendard 1.3.9 with condensed widths (95–80%), tighter line spacing (1.080em) and baked-in tabular figures. SIL OFL 1.1.*

## 다운로드

[Releases](../../releases)에서 받으세요.

| 파일 | 내용 |
|---|---|
| `Pretender-<버전>.zip` | Pretender 10종 |
| `PretenderSL-<버전>.zip` | PretenderSL 10종 |
| `PretenderTF-<버전>.zip` | Pretender TF 10종 |
| `PretenderSLTF-<버전>.zip` | PretenderSL TF 10종 |
| `Pretender-All-<버전>.zip` | 위 40종 전부 |
| `*.mobileconfig` | iOS·iPadOS 설치 프로파일 (패밀리별 10종) |

## 구성

4개 패밀리 × 폭 5종 × Regular·Bold = 40종. 패밀리 이름 뒤 숫자가 폭입니다 (100%는 숫자 없음).
예: `Pretender 90 Bold`, `PretenderSL TF 85 Regular`.

| 패밀리 | 줄간격 | 숫자 |
|---|---|---|
| **Pretender** | 1.193em (원본 그대로) | 비례폭 |
| **PretenderSL** | 1.080em | 비례폭 |
| **Pretender TF** | 1.193em | 고정폭, 글자 93% |
| **PretenderSL TF** | 1.080em | 고정폭, 글자 93% |

| 폭 | 숫자 칸 폭 (TF) |
|---|---|
| 100% | 1258 |
| 95% | 1195 |
| 90% | 1132 |
| 85% | 1069 |
| 80% | 1006 |

(upem 2048)

### 특징

- **Bold = Pretendard SemiBold.** Bold 슬롯(weight 700)에 SemiBold를 넣어서, 앱의 B 버튼으로 Regular↔SemiBold가 바뀝니다.
- **Bold 숫자 폭 = Regular.** 굵게 바꿔도 숫자 위치가 밀리지 않습니다.
- **폭 축소(95/90/85/80).** 높이는 그대로 두고 가로만 줄였습니다. 커닝과 마크 위치도 같은 비율로 맞췄습니다.
- **TF (Tabular Figures).** 숫자 0–9가 Pretendard의 `tnum` 글리프를 직접 가리킵니다. OpenType 기능을 지원하지 않는 앱에서도, 커닝을 켠 앱에서도 숫자 칸 폭이 항상 같습니다. 숫자 글자 모양만 가로 93%로 좁혀 양옆 여백을 조금 넓혔고, 문장부호(`, . : ;`)는 비례폭 그대로입니다.
- **SL (Short Line).** 줄간격을 1.193em에서 1.080em으로 줄였습니다 (hhea·OS/2 typo·usWin 모두 1765/−447).

## 설치

- **설치 스크립트 (Windows·macOS):** `release` 폴더에서 실행합니다. 아래 두 묶음 중 하나 또는 둘 다 골라,
  가장 최근 날짜 폴더(`release/<yyMMddE>/`)의 폰트를 현재 사용자용으로 설치합니다.
  1. Pretender + Pretender TF (줄간격 1.193)
  2. PretenderSL + PretenderSL TF (줄간격 1.080)

  | OS | 실행 | 설치 위치 |
  |---|---|---|
  | Windows | `install-windows.cmd` 더블클릭 | `%LOCALAPPDATA%\Microsoft\Windows\Fonts` (관리자 권한 불필요) |
  | macOS | `install-macos.command` 더블클릭 (또는 `bash install-macos.command`) | `~/Library/Fonts` |

  같은 묶음의 이전 버전 파일은 먼저 지웁니다. Windows에서 이전 버전이 모든 사용자용(`C:\Windows\Fonts`)으로
  설치돼 있으면 경고만 하므로, 설정 → 개인 설정 → 글꼴에서 제거한 뒤 다시 실행하세요.
  환경 변수 `PRETENDER_DRYRUN=1`을 주면 설치하지 않고 할 일만 보여줍니다.
- **직접 설치:** zip을 풀고 `.ttf`를 설치합니다. 이전 버전이 있으면 먼저 지우고 설치하세요.
- **iOS·iPadOS:** `.mobileconfig`를 열고 설정 → 일반 → VPN 및 기기 관리에서 설치합니다. 서명되지 않은 프로파일이라 "확인되지 않음"으로 표시되지만, 폰트만 들어 있습니다. 설치한 폰트는 사용자 폰트를 지원하는 앱(Pages, Word, GoodNotes 등)에서만 쓸 수 있습니다.

## 빌드

```
pip install -r requirements.txt
python build.py <Pretendard-1.3.9 폴더>      # dist/fonts/ 에 40종
python package.py                            # release/<yyMMddE>/ 에 zip·mobileconfig
```

`<Pretendard-1.3.9 폴더>`는 [Pretendard 1.3.9 릴리스](https://github.com/orioncactus/pretendard/releases/tag/v1.3.9)를 푼 폴더입니다.
원본은 `public/static/alternative/Pretendard-Regular.ttf`, `Pretendard-SemiBold.ttf`를 씁니다.
날짜 폴더 이름은 `build.py`의 `RELEASE`에서 만듭니다 (2026.11.17 → `261117火`, 요일은 일본어 로케일 한자).

```
release/
  install-windows.cmd
  install-macos.command
  261117火/      zip 5개, mobileconfig 4개, RELEASE_NOTES.md (git에는 넣지 않음)
```

`copy-to-onedrive-w-src.cmd`는 설치 스크립트 2개와 가장 최근 날짜 폴더를
`%OneDriveConsumer%\w\src\# font\Pretender (from Pretendard)\`에 복사합니다. 첫 번째 인수로 다른 대상 폴더를 줄 수 있습니다.

## 라이선스

[SIL Open Font License 1.1](OFL.txt) — 원본 Pretendard와 같습니다.
"Pretendard"는 OFL 예약 이름(Reserved Font Name)이라 수정본의 폰트 이름으로 쓸 수 없어서 Pretender로 바꿨습니다.

원본: Pretendard © 2021 Kil Hyung-jin. Pretendard는 Inter(Rasmus Andersson), Source Han Sans(Adobe), M PLUS 1p(Coji Morishita)를 바탕으로 합니다.
