<p align="center">
  <img src="docs/banner.svg" width="100%" alt="Ableton Max MCP — MCP 클라이언트와 Ableton Live를 로컬에서 연결합니다" />
</p>

<p align="center">
  <img alt="Python 3.11 or later" src="https://img.shields.io/badge/Python-3.11%2B-97f6d0?style=flat-square&amp;labelColor=1b2030" />
  <img alt="MCP over stdio" src="https://img.shields.io/badge/MCP-stdio-ac9cff?style=flat-square&amp;labelColor=1b2030" />
  <img alt="Bundled Remote Script for Live 11 and later" src="https://img.shields.io/badge/Live%20Bridge-Live%2011%2B-ff996e?style=flat-square&amp;labelColor=1b2030" />
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>한국어</strong>
  <br/>
  <a href="#quickstart">빠른 시작</a> · <a href="#tools">도구 목록</a> · <a href="#midi">MIDI 만들기</a> · <a href="#scope">지원 범위</a> · <a href="#help">문제 해결</a>
</p>

# Ableton Max MCP

AI에게 지금 열어 둔 Live Set의 클립, MIDI 음표, 장치 값을 물어보세요. 필요하면 새 MIDI 파일도 저장할 수 있습니다. **MCP 서버와 Live 연결 스크립트가 이 저장소에 모두 들어 있습니다.**

<a id="quickstart"></a>

## 프롬프트 하나로 설치하기

**Live를 사용하는 컴퓨터에서** 터미널을 실행할 수 있는 코딩 에이전트에 아래 블록을 그대로 붙여 넣으세요. 아래쪽 수동 설치 설명은 건너뛰어도 됩니다.

```text
지금 쓰는 MCP 클라이언트에 https://github.com/udonsari0101/Ableton-Max-MCP 를 설치해 줘.
저장소를 내 계정의 고정 폴더에 받고, Python 3.11 이상과 실제 Live User Library 경로를 확인해 줘.
python install.py --help를 보고 이 클라이언트에 맞는 옵션으로 --dry-run 후 실제 설치까지 진행해 줘.
자동 등록을 지원하지 않으면 --client manual로 출력한 stdio 설정을 이 클라이언트에 직접 등록해 줘.
기존 설정과 다른 스크립트는 보존하고 MIDI 저장은 꺼 둬. Live를 강제로 닫거나 Set을 수정하지 마.
stdio 자체 검사와 python install.py --check 결과를 따로 확인하고, 가능하면 get_session_info도 호출해 줘.
확인한 결과와 Control Surface 선택 등 내가 직접 해야 할 일만 알려 줘.
```

> **Live에서 한 번만 설정하세요.** 설치 뒤 Live를 다시 시작하고 **설정 / 환경설정 → Link, Tempo & MIDI → Control Surface**의 빈 줄에 **AbletonMaxMCP**를 선택하세요. MCP 클라이언트도 다시 불러오세요. 설치기는 Live 환경설정을 직접 바꾸지 않습니다.

**공개 프리뷰 · 0.2.0** · 도구 7개로 서버 기능과 Live 정보를 조회합니다. 파일 출력을 켜면 저장 도구 1개가 추가됩니다. 열린 Live Set은 변경하지 않습니다.

### 이렇게 요청해 보세요

| 원하는 작업 | MCP 클라이언트에 입력할 예시 |
|---|---|
| 세션 살펴보기 | “지금 템포와 박자가 어떻게 돼? 세 번째 씬에 클립이 있는 트랙도 찾아줘.” |
| 음표 읽기 | “Keys 트랙에서 클립이 있는 첫 Session 슬롯을 찾아서 처음 네 박의 음높이와 세기를 보여줘.” |
| 음색 확인 | “Keys 트랙에 걸린 장치 목록을 보여주고, 첫 리버브에서 읽을 수 있는 파라미터 값을 알려줘.” |
| 변주 만들기 | “리듬은 유지하고 마지막 음만 두 반음 올려서 새 MIDI로 저장해 줘.” 먼저 [파일 출력](#midi)을 켜세요. |

<a id="manual"></a>

## 직접 설치하기

**Live 11 이상**과 `venv`, `pip`가 포함된 **Python 3.11 이상**이 필요합니다. 처음 설치할 때 [공식 MCP SDK](https://github.com/modelcontextprotocol/python-sdk) 등 Python 패키지를 받습니다. 다른 GitHub 프로젝트, Max for Live 장치, 서버용 API 키나 별도 브리지는 필요 없습니다.

### 1. 저장소 받기

[ZIP 다운로드](https://github.com/udonsari0101/Ableton-Max-MCP/archive/refs/heads/main.zip) 후 계속 사용할 폴더에 압축을 풀고 그 안에서 터미널을 여세요. Git을 사용한다면 아래 명령으로 받을 수 있습니다.

```sh
git clone https://github.com/udonsari0101/Ableton-Max-MCP.git
cd Ableton-Max-MCP
```

### 2. 사용할 클라이언트 하나에 설치하기

필요하면 `python` 대신 Windows에서 Python 3.13 설치 시 `py -3.13`을, macOS에서 `python3`를 사용하세요. Codex에서는 아래 두 명령으로 먼저 대상 경로를 보고 설치합니다.

```sh
python install.py --client codex --dry-run
python install.py --client codex
```

| 클라이언트 | `python install.py` 뒤에 붙일 인수 |
|---|---|
| Codex | `--client codex` · `$CODEX_HOME/config.toml` 또는 `~/.codex/config.toml` 사용 |
| Claude Desktop | `--client claude-desktop` · Windows와 macOS의 [데스크톱 설정 파일](https://modelcontextprotocol.io/docs/develop/connect-local-servers) 사용 |
| `mcpServers`가 있는 일반 JSON 설정 | `--client json --config "/path/to/mcp.json"` · 실제 설정 파일 경로 지정 |
| 그 외 stdio 클라이언트 | `--client manual` · 설치하고 클라이언트에 등록할 명령과 인수를 출력 |

User Library 위치를 옮겼다면 두 명령 모두에 `--user-library "/path/to/User Library"`를 붙이세요. `Remote Scripts`가 들어갈 상위 폴더를 지정합니다. 기본 경로는 Windows 문서 폴더 또는 macOS 음악 폴더 아래의 `Ableton/User Library`입니다. [Live 공식 설치 안내](https://help.ableton.com/hc/en-us/articles/209072009-Installing-third-party-remote-scripts)

설치기는 저장소 안에 `.venv-mcp`를 만들고 실제 stdio 통신을 검사한 뒤 [내장 스크립트](src/ableton_max_mcp/AbletonMaxMCP/__init__.py)를 `Remote Scripts/AbletonMaxMCP/__init__.py`에 복사합니다. 기존 클라이언트 설정을 백업한 뒤 `ableton` 항목을 추가합니다. 같은 설정은 그대로 두고 다른 설정과 충돌하면 중단합니다. 설치 폴더는 옮기지 마세요. 수동 모드에서는 클라이언트 설정을 바꾸지 않습니다.

### 3. Live에서 활성화하고 연결 확인하기

Live를 다시 시작하고 위에서 안내한 대로 **AbletonMaxMCP**를 선택한 뒤 Set을 여세요. 이어서 다음 명령을 실행합니다.

```sh
python install.py --check
```

설치 중 `"stdio": "ok"`는 로컬 MCP 서버가 응답했다는 뜻입니다. 별도의 Live 연결 검사에 성공하면 지금 열려 있는 Set 정보가 아래 예시처럼 나옵니다.

```json
{"tempo_bpm":124.0,"playing":false,"time_signature":[4,4],"tracks":3,"scenes":5}
```

클라이언트를 다시 불러온 뒤 `get_capabilities`와 `get_session_info`를 호출해 달라고 하세요. 첫 번째는 Live를 닫아 둔 상태에서도 동작합니다.

<details>
<summary>0.1에서 업데이트하거나 직접 등록하는 경우</summary>

0.2부터 이 저장소에 Remote Script가 포함됩니다. Live에서 **AbletonMaxMCP**를 선택하세요. 다른 Control Surface는 그대로 두어도 됩니다. 기존 `ableton` 항목이 `uvx`를 사용한다면 `python install.py --client manual`을 실행하세요. 설정을 백업하고 해당 항목의 명령과 인수만 설치기에 표시된 값으로 교체하세요. 직접 지정했던 출력 폴더는 유지합니다.

Codex에서는 아래 예시의 Python 경로를 설치기가 출력한 실제 절대 경로로 바꾸세요. 예시는 기본 읽기 전용 설정입니다.

```toml
[mcp_servers.ableton]
command = "/absolute/path/to/Ableton-Max-MCP/.venv-mcp/bin/python"
args = ["-I", "-m", "ableton_max_mcp.server"]
```

Windows 실행 파일은 `.venv-mcp/Scripts/python.exe`입니다. 서버 등록 인수에는 `--check`와 `--self-test`를 넣지 마세요.

</details>

<a id="tools"></a>

## 도구 목록

모든 번호는 **0부터** 셉니다. 첫 트랙은 `track_index=0`입니다. 앞에 빈 슬롯이 두 개 있더라도 세 번째 씬의 클립은 `slot_index=2`입니다. 시간 단위는 **4분음표 한 박**이며 시작은 0입니다.

| 도구 | 입력 | 결과 |
|---|---|---|
| `get_capabilities` | 없음 | 통신 방식, Live 접근 범위, 박 단위, 파일 출력 설정 |
| `get_session_info` | 없음 | 템포, 박자, 재생 상태, 트랙 수, 씬 수 |
| `list_tracks` | 페이지 | 리턴 트랙과 Main을 제외한 트랙 번호와 이름 |
| `get_track_details` | `track_index` | MIDI 입력 여부, 그룹 여부, 음소거, 솔로, 볼륨과 팬의 원시 값, 최상위 장치 |
| `list_clips` | `track_index`, `view`, 페이지 | 클립이 있는 Session 슬롯 또는 Arrangement 클립의 이름과 길이. Arrangement에서는 시작 박도 제공 |
| `read_midi_notes` | `track_index`, `slot_index`, `start`, `beats` | 지정한 Session 클립 범위에서 시작하는 음의 피치, 시작, 길이, 세기, 음소거 상태 |
| `get_device_parameters` | `track_index`, `device_index`, 페이지 | 장치가 공개한 파라미터의 이름, 번호, 원시 값 |
| `create_midi_file` | `notes`, `bpm` | 선택 기능. 편집용 클립을 저장하고 파일명·지문·음표 수·시계 정보 반환 |

- **페이지**는 `start`(목록에서 건너뛸 행 수, 기본 0)와 `limit`(기본 32, 최대 128)으로 지정합니다. `list_clips`는 `view="session"`(기본) 또는 `"arrangement"`를 지원합니다.
- **음표 조회**에서는 클립 안의 시작 박 `start`(기본 0)와 조회 길이 `beats`(기본 4, 최대 64)를 지정합니다. 한 번에 최대 512음까지 받을 수 있습니다. 음이 많으면 구간을 줄이세요.
- **번호**는 트랙·클립·장치의 순서를 바꾸면 달라질 수 있습니다. 편집 후 목록을 다시 조회하세요. 값을 순차적으로 읽으므로 재생 중이거나 자동화가 있으면 호출 사이에 값이 달라질 수 있습니다.

<a id="midi"></a>

## MIDI 만들기

파일 저장은 기본으로 꺼져 있습니다. 최초 설치 시 `--midi-dir`에 기존 폴더의 절대 경로를 지정해도 됩니다. 나중에 켜려면 클라이언트 설정에서 `ableton` 항목을 편집하세요. 출력 폴더를 먼저 만들고 서버 인수 끝에 `--midi-dir`과 해당 폴더의 **절대 경로**를 추가하세요. 예를 들어 기존 `args` 배열을 아래처럼 바꾼 뒤 MCP 클라이언트를 다시 시작합니다. 이 도구는 Live를 닫아 둔 상태에서도 작동합니다.

```json
[
  "-I", "-m", "ableton_max_mcp.server",
  "--midi-dir", "D:/Music/MIDI"
]
```

직접 관리하는 폴더를 사용하세요. macOS에서는 `/Users/you/Music/MIDI`처럼 지정할 수 있습니다. 클라이언트는 음표를 전달하고 서버가 지정된 폴더 안에서 파일 이름을 정합니다.

**예시** · 124 BPM으로 도–미–솔을 연주하고 마지막 솔은 두 박 유지합니다. 다음은 `create_midi_file`에 전달할 값입니다.

```json
{
  "bpm": 124,
  "notes": [
    {"pitch": 60, "start": 0, "duration": 1, "velocity": 90},
    {"pitch": 64, "start": 1, "duration": 1, "velocity": 84},
    {"pitch": 67, "start": 2, "duration": 2, "velocity": 78}
  ]
}
```

결과에 표시된 `clip-….mid`를 악기가 연결된 MIDI 트랙으로 끌어다 놓으세요. 파일은 한 트랙이며 4분음표당 960틱입니다. 예시의 마지막 음은 **3840틱**에서 끝납니다. 같은 클립을 다시 요청하면 동일한 파일을 재사용합니다. 사용자가 그 파일을 직접 고쳤다면 덮어쓰기를 거부합니다.

<details>
<summary>파일 형식과 입력 한도</summary>

- 음표 1–4,096개, MIDI 피치 0–127, 정수 세기 1–127(기본 90), 20–400 BPM(기본 120)을 지원합니다.
- 시작은 0박 이상, 끝은 4,096박 이하여야 합니다. 반올림 후 음표 길이는 최소 1틱입니다. 화음과 같은 음의 연속 재발음은 허용하며 같은 피치가 겹치면 저장하지 않습니다.
- 음표에는 피치·시작·길이·세기만 넣습니다. 조회한 데이터를 사용할 때는 음소거된 음을 빼고 나머지 음에서도 `muted` 필드를 제거하세요. 발췌를 0초부터 시작하려면 시작 박을 그만큼 앞당깁니다. 장치, 루프, 페달, 연주 표현 데이터와 자동화는 복사하지 않습니다.

</details>

<a id="scope"></a>

## 지원 범위

| 분야 | 현재 공개판에서 가능 | 현재 미지원 |
|---|---|---|
| Live Set | 세션 상태, 트랙과 믹서 조회 | 재생 제어, 믹서 변경, Set 저장과 다시 열기 |
| 클립 | Session·Arrangement 목록, Session MIDI 음표 조회 | Arrangement 음표 조회, Live 안에서 클립 직접 생성·수정·삭제 |
| 장치 | 최상위 장치 이름, 노출된 파라미터 값 | Rack 내부 탐색, 악기·플러그인 로딩, 파라미터·자동화 변경 |
| 파일 | 선택형 단일 트랙 MIDI 생성 | 임의 파일 읽기, 전체 프로젝트 왕복, 오디오 렌더와 Stem 출력 |

**검증 범위** · Windows와 Python 3.13에서 실제 MCP stdio 클라이언트를 사용하고 설치한 Remote Script를 모의 Live 객체와 연결했습니다. 설치·재실행, 설정 충돌, Live 정보 조회와 MIDI 재판독을 확인했습니다. 실제 Live 애플리케이션 연결과 macOS 동작은 아직 검증하지 않았습니다.

<a id="help"></a>

## 문제 해결

| 증상 | 확인할 내용 |
|---|---|
| User Library를 찾지 못함 | Live의 라이브러리 설정에서 위치를 확인한 뒤 `--user-library`로 지정하세요. |
| Control Surface 목록에 표시되지 않음 | `User Library/Remote Scripts/AbletonMaxMCP/__init__.py` 위치와 폴더가 두 겹으로 생기지 않았는지 확인하고 Live를 다시 시작하세요. |
| Live 응답 없음 | Set을 열고 Control Surface를 확인한 뒤 `python install.py --check`로 재시도하세요. UDP 17611 포트는 스크립트 한 개만 사용할 수 있습니다. |
| 클라이언트에 도구가 없음 | 클라이언트를 다시 불러오고 설치 때 표시된 절대 경로가 유효한지 확인하세요. 수동 모드에서는 출력한 설정을 직접 등록해야 합니다. |
| 설치 중 충돌 | 기존 항목이나 스크립트를 확인하세요. 클라이언트 설정은 수동 모드로 비교하고, 다른 버전의 스크립트는 교체 전에 별도 위치에 백업하세요. |
| 응답이 너무 큼 | 한 번에 요청할 행 수나 클립의 조회 구간을 줄이세요. |

**개인정보** · 스크립트는 UDP `127.0.0.1:17611`에서만 수신합니다. 같은 컴퓨터에 있는 다른 프로세스도 같은 정보를 조회할 수 있습니다. MCP 클라이언트는 요청한 트랙 이름, 음표 등의 값을 받습니다. 민감한 Set을 열기 전에 클라이언트의 모델과 데이터 설정을 확인하세요.

독립 커뮤니티 프로젝트이며 Ableton과 공식 제휴 관계는 없습니다.
