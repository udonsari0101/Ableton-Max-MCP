<p align="center">
  <img src="docs/banner.svg" width="100%" alt="Ableton Max MCP — MCP 클라이언트와 Ableton Live를 로컬에서 연결합니다" />
</p>

<p align="center">
  <img alt="Python 3.11 or later" src="https://img.shields.io/badge/Python-3.11%2B-97f6d0?style=flat-square&amp;labelColor=1b2030" />
  <img alt="MCP over stdio" src="https://img.shields.io/badge/MCP-stdio-ac9cff?style=flat-square&amp;labelColor=1b2030" />
  <img alt="AbletonOSC on Live 11 and later" src="https://img.shields.io/badge/AbletonOSC-Live%2011%2B-ff996e?style=flat-square&amp;labelColor=1b2030" />
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>한국어</strong>
  <br/>
  <a href="#quickstart">빠른 시작</a> · <a href="#tools">도구 목록</a> · <a href="#midi">MIDI 만들기</a> · <a href="#scope">지원 범위</a> · <a href="#help">문제 해결</a>
</p>

# Ableton Max MCP

Ableton Live에서 열어 둔 Set에 대해 AI에게 물어보세요. 클립을 찾고, 화음을 구성하는 음을 읽고, 트랙에 걸린 이펙트를 확인할 수 있습니다. 파일 출력을 켜면 AI가 제안한 변주를 **새 MIDI 파일로 저장**해 Live에 직접 끌어다 놓을 수도 있습니다.

> **공개 프리뷰 · 0.1.0** — 기본 도구 7개로 Live 상태와 서버 기능을 조회합니다. 출력 폴더를 지정하면 MIDI 저장 도구 1개가 추가됩니다. 열려 있는 Live Set은 변경하지 않습니다.

### 이렇게 요청해 보세요

| 원하는 작업 | MCP 클라이언트에 입력할 예시 |
|---|---|
| 세션 살펴보기 | “지금 템포와 박자가 어떻게 돼? 세 번째 씬에 클립이 있는 트랙도 찾아줘.” |
| 음표 읽기 | “Keys 트랙에서 클립이 있는 첫 Session 슬롯을 찾아서 처음 네 박의 음높이와 세기를 보여줘.” |
| 음색 확인 | “Keys 트랙에 걸린 장치 목록을 보여주고, 첫 리버브에서 읽을 수 있는 파라미터 값을 알려줘.” |
| 변주 만들기 | “리듬은 유지하고 마지막 음만 두 반음 올려서 새 MIDI로 저장해 줘.” 먼저 [파일 출력](#midi)을 켜세요. |

<a id="quickstart"></a>

## 빠른 시작

**Git**, [uv](https://docs.astral.sh/uv/getting-started/installation/), stdio를 지원하는 MCP 클라이언트가 필요합니다. 서버는 Python 3.11 이상과 공식 [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)를 사용합니다. Live를 조회하려면 **Ableton Live 11 이상**과 별도의 [AbletonOSC](https://github.com/ideoforms/AbletonOSC/tree/0ca68214bd62c9b5cb641ca34006cfd70ba94430) Remote Script를 설치하세요. Max for Live 장치, 모델 가중치, 서버용 API 키는 필요하지 않습니다.

### 1. Live 연결

1. [AbletonOSC 다운로드](https://github.com/ideoforms/AbletonOSC/archive/0ca68214bd62c9b5cb641ca34006cfd70ba94430.zip) 후 압축을 풀고 `__init__.py`가 들어 있는 폴더 이름을 `AbletonOSC`로 바꿉니다.
2. **User Library → Remote Scripts** 아래에 해당 폴더를 넣습니다. 최종 경로가 `Remote Scripts/AbletonOSC/__init__.py`인지 확인하세요. [Ableton 공식 설치 안내](https://help.ableton.com/hc/en-us/articles/209072009-Installing-third-party-remote-scripts)
3. Live를 다시 시작합니다. **Settings / Preferences → Link, Tempo & MIDI → Control Surface**에서 **AbletonOSC**를 선택하고 Set을 엽니다.

MCP 서버는 `127.0.0.1:11000`으로 질의를 보내고 UDP `11001`에서 응답을 받습니다. AbletonOSC는 별도 네트워크 설정을 사용하며 다른 OSC 클라이언트의 쓰기 요청도 처리할 수 있습니다. 신뢰하는 컴퓨터에서 사용하고 해당 포트의 수신 범위를 로컬로 제한하세요.

### 2. 연결 확인

```sh
uvx --from git+https://github.com/udonsari0101/Ableton-Max-MCP.git ableton-max-mcp --check
```

처음 실행하면 패키지와 의존성을 가져옵니다. 연결에 성공하면 JSON 한 건을 출력하고 종료합니다. 트랙 3개와 씬 5개가 있는 Set에서 재생을 멈춘 상태라면 다음과 같은 결과가 나옵니다.

```json
{"tempo_bpm":124.0,"time_signature":[4,4],"playing":false,"tracks":3,"scenes":5}
```

### 3. MCP 클라이언트에 등록

사용 중인 클라이언트의 기존 MCP 설정에 `ableton` 항목을 추가합니다. 서버가 요청을 계속 받을 수 있도록 설정에는 `--check`를 넣지 마세요.

```json
{
  "mcpServers": {
    "ableton": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/udonsari0101/Ableton-Max-MCP.git",
        "ableton-max-mcp"
      ]
    }
  }
}
```

<details>
<summary><strong>Codex · TOML 설정</strong></summary>

```toml
[mcp_servers.ableton]
command = "uvx"
args = ["--from", "git+https://github.com/udonsari0101/Ableton-Max-MCP.git", "ableton-max-mcp"]
```

</details>

<details>
<summary><strong>로컬 복제본에서 실행하거나 특정 버전으로 고정하기</strong></summary>

```sh
git clone https://github.com/udonsari0101/Ableton-Max-MCP.git
cd Ableton-Max-MCP
uv run ableton-max-mcp --check
```

로컬 복제본을 사용하려면 클라이언트에서 실행 명령을 `uv`로, 인수를 `["--directory", "/absolute/path/to/Ableton-Max-MCP", "run", "ableton-max-mcp"]`로 지정합니다. 실제 절대 경로를 사용하세요. 특정 Git 버전으로 고정하려면 uvx 설정에서 `.git`으로 끝나는 주소에 `@<commit-sha>`를 붙입니다.

</details>

클라이언트를 다시 시작한 뒤 `get_capabilities`와 `get_session_info`를 순서대로 호출해 달라고 하세요. 첫 번째 도구는 Live를 열지 않아도 서버 기능을 알려 줍니다. 두 번째 도구는 Live 연결까지 확인합니다.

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

파일 저장은 기본으로 꺼져 있습니다. 출력 폴더를 먼저 만들고 서버 인수 끝에 `--midi-dir`과 해당 폴더의 **절대 경로**를 추가하세요. 예를 들어 기존 `args` 배열을 아래처럼 바꾼 뒤 MCP 클라이언트를 다시 시작합니다. 이 도구는 Live를 닫아 둔 상태에서도 작동합니다.

```json
[
  "--from", "git+https://github.com/udonsari0101/Ableton-Max-MCP.git",
  "ableton-max-mcp", "--midi-dir", "D:/Music/MIDI"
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

**검증 범위** · Windows와 Python 3.13에서 실제 MCP stdio 클라이언트를 사용했습니다. [AbletonOSC의 처리 코드](https://github.com/ideoforms/AbletonOSC/tree/0ca68214bd62c9b5cb641ca34006cfd70ba94430)에는 모의 Live 객체를 연결해 도구 발견, OSC 응답, 입력 검증, MIDI 재판독과 재요청을 확인했습니다. 실제 Live 애플리케이션을 연결한 전 과정과 macOS 호환성은 아직 검증하지 않았습니다.

<a id="help"></a>

## 문제 해결

| 증상 | 확인할 내용 |
|---|---|
| `/live/…` 응답 없음 | Control Surface가 켜져 있는지 보고 Set을 연 뒤 `--check`를 실행하세요. 특정 호출만 실패하면 번호를 다시 확인하고 조회 구간을 줄이세요. 큰 응답은 UDP 패킷 한도를 넘을 수 있습니다. |
| UDP 11001을 사용할 수 없음 | 다른 OSC 수신 프로그램이나 중복 실행한 MCP 서버를 종료하세요. 동시에 한 프로그램만 응답 포트를 사용할 수 있습니다. |
| 터미널에 아무것도 나오지 않음 | stdio 서버는 표준 입력에서 클라이언트 요청을 기다립니다. 한 번만 확인하려면 `--check`를 사용하세요. |
| 클라이언트가 `uvx`를 찾지 못함 | `where.exe uvx` 또는 `command -v uvx`에 표시된 실행 파일의 절대 경로를 지정하세요. |
| MIDI 저장 도구가 보이지 않음 | 폴더가 있는지, `--midi-dir`이 `ableton-max-mcp` 뒤에 있는지 확인하고 클라이언트를 다시 시작하세요. |

**개인정보** · 브리지는 로컬에서 실행됩니다. 트랙 이름과 음표 등 조회 결과는 MCP 클라이언트로 전달됩니다. 민감한 Set을 열기 전에 클라이언트의 모델과 데이터 처리 설정을 확인하세요.

독립 커뮤니티 프로젝트입니다. [AbletonOSC](https://github.com/ideoforms/AbletonOSC)는 별도로 설치합니다. Ableton과 공식 제휴 관계는 없습니다.
