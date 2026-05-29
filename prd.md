# **Asterisk 및 FreePBX 환경 기반 실시간 AI 콜센터와 Hermes Agent 연계 아키텍처 및 MVP 구현 모델 심층 연구**

## **1\. 서론 및 기술적 배경**

현대의 통신 인프라와 인공지능 기술의 결합은 단순한 자동 응답 시스템(IVR)을 넘어, 인지 능력과 자율적 판단을 수행하는 에이전트 기반의 실시간 양방향 콜센터로 진화하고 있다. 전통적인 사설 교환기(PBX) 환경, 특히 전 세계적으로 가장 널리 사용되는 오픈소스 텔레포니 엔진인 Asterisk와 그 그래픽 사용자 인터페이스(GUI)인 FreePBX는 오랫동안 결정론적인 다이얼 트리와 사전에 녹음된 정적 음성 파일에 의존해 왔다. 그러나 최근 Asterisk 아키텍처 내에 AudioSocket 프로토콜과 같은 실시간 원시 오디오 스트리밍 기술이 도입됨에 따라, SIP(Session Initiation Protocol) 기반의 전화망에서 발생하는 실시간 오디오 트래픽을 인공지능 추론 서버로 지연 없이 전달하는 것이 가능해졌다.1  
이러한 텔레포니 계층의 발전과 병행하여, 대규모 언어 모델(LLM)을 활용하는 인공지능 생태계 역시 단순한 텍스트 입출력을 넘어 '도구(Tool)'를 조작하고, 장기적인 '기억(Memory)'을 유지하며, 독립적인 프로세스를 스케줄링하는 자율형 에이전트(Autonomous Agent) 패러다임으로 전환되었다. 특히 Nous Research에서 개발한 Hermes Agent는 단일 세션에 국한된 챗봇의 한계를 극복하고, 지속적인 상태 유지, 자가 발전형 스킬(Self-evolving skills) 생성, 로컬 및 클라우드 환경을 아우르는 샌드박스 실행 능력을 갖춘 최상위 수준의 오픈소스 프레임워크로 자리 잡았다.5  
본 연구 보고서는 Asterisk 및 FreePBX로 구축된 기존의 통신 인프라를 Hermes Agent의 인지 및 추론 엔진과 매끄럽게 연계(Integration)하여 완전한 형태의 실시간 AI 콜센터를 구축하는 아키텍처 방법론을 심도 있게 분석한다. 이 과정에서 오디오 스트리밍의 지연(Latency) 관리, 화자 개입(Barge-in) 처리를 위한 음성 활동 감지(VAD) 메커니즘, 그리고 에이전트의 메모리 및 도구 호출 파이프라인을 수학적, 구조적으로 규명한다. 나아가 이 통합 아키텍처를 기반으로 실제 비즈니스 환경에 즉각적으로 적용하여 가치를 창출할 수 있는 세 가지의 진보된 최소 기능 제품(MVP, Minimum Viable Product) 프로젝트 모델을 제안한다.

## **2\. 텔레포니 인프라 계층: Asterisk와 AudioSocket 프로토콜 명세**

AI 콜센터를 구축하기 위한 첫 번째 관문은 공중교환전화망(PSTN)이나 VoIP 네트워크를 통해 인입되는 통화의 오디오 데이터를 AI 애플리케이션으로 전송하는 것이다. 과거 Asterisk 환경에서 외부 시스템과 통신하기 위해서는 주로 AGI(Asterisk Gateway Interface)나 EAGI(Extended AGI), 또는 ARI(Asterisk REST Interface)를 사용해야 했다. 그러나 ARI는 본질적으로 통화의 상태를 제어하는 제어 평면(Control Plane)의 메커니즘일 뿐, 실시간 미디어 스트림 자체를 추출하여 전송하는 데에는 구조적인 한계가 존재했다.10 이를 극복하기 위해 도입된 것이 바로 AudioSocket 프로토콜이다.

### **2.1. AudioSocket 프로토콜의 구조와 데이터 프레이밍**

Asterisk 18 버전부터 공식 채널 드라이버 및 다이얼플랜 애플리케이션으로 편입된 AudioSocket은 TCP 기반의 단순하고 가벼운 양방향 오디오 스트리밍 프로토콜이다.3 이 프로토콜의 핵심 설계 철학은 오버헤드를 극단적으로 최소화하여 실시간 통신 환경에서 지연 시간을 줄이는 데 있다.  
AudioSocket의 모든 패킷은 3바이트의 고정 길이 헤더와 가변 길이의 페이로드로 구성되는 프레이밍(Framing) 구조를 가진다. 헤더의 첫 1바이트는 메시지의 유형(Type)을 정의하며, 이어지는 2바이트는 빅엔디안(Big-endian) 방식의 부호 없는 정수(Unsigned integer)로 페이로드의 크기를 명시한다.2 시스템 내부에서 사용되는 주요 메시지 유형과 그 특성은 다음과 같은 체계로 분류된다.

| 메시지 유형 식별자 | 16진수 코드 | 페이로드 특성 및 프로토콜 내 역할 |
| :---- | :---- | :---- |
| HANGUP | 0x00 | 페이로드가 없는 3바이트(0x00 0x00 0x00) 메시지로, Asterisk 채널 종료 시 전송되어 TCP 연결의 우아한 해제(Graceful teardown)를 지시한다. |
| UUID | 0x01 | 통화를 고유하게 식별하는 UUID 문자열을 전달하며, 다중 스레드 환경에서 세션 컨텍스트를 분리하는 데 사용된다. |
| DTMF | 0x03 | 사용자가 전화기 키패드를 누를 때 발생하는 이벤트를 1바이트 ASCII 문자(0-9, \*, \#, A-D)로 전달하여 AI가 IVR 입력을 인지하게 한다. |
| AUDIO | 0x10 | 16-bit signed linear PCM 오디오 데이터로, 8kHz 샘플링 레이트 기준 정확히 320바이트의 고정 길이 페이로드를 갖는다. |
| ERROR | 0xff | 애플리케이션 수준의 에러가 발생했을 때 전송되며, 선택적으로 애플리케이션 특정 에러 코드를 페이로드에 포함한다. |

이 프로토콜에서 가장 주의해야 할 기술적 제약은 0x10 유형의 오디오 페이로드가 정확하게 320바이트 단위로 전달되어야 한다는 점이다.2 Asterisk 측은 활성 통화가 진행되는 동안 320바이트 단위의 프레임을 끊임없이 미들웨어 서버로 밀어낸다(Push). 역으로, 미들웨어 측의 Text-to-Speech (TTS) 엔진이 생성한 응답 오디오를 Asterisk로 다시 스트리밍할 때에도 이 규칙은 엄격하게 적용된다. 만약 버퍼의 길이가 320바이트에 미치지 못한다면 남은 공간을 무음 바이트(\\x00)로 패딩(Padding)하여 길이를 맞추어야 하며, 초과할 경우 데이터를 320바이트 단위로 분할하여 전송해야 한다.2 이를 준수하지 않을 경우 Asterisk의 audioop 모듈에서 에러가 발생하거나 오디오 스트림의 타이밍 동기화가 완전히 무너져 치명적인 음질 저하를 초래한다.2 또한, GSM과 같이 160 샘플당 33바이트만을 반환하는 고압축 코덱을 사용할 경우, AudioSocket 서버 내부에서 PCM 리니어 포맷으로의 리샘플링 및 버퍼링 처리가 필수적으로 선행되어야만 정상적인 양방향 통신이 성립된다.12

### **2.2. FreePBX 라우팅 및 다이얼플랜(Dialplan) 통합**

이러한 AudioSocket 기반의 텔레포니 계층을 FreePBX 그래픽 인터페이스와 결합하기 위해서는 커스텀 다이얼플랜의 삽입이 필수적이다. FreePBX는 인바운드 트렁크(Trunk) 생성 및 라우팅 목적지 설정에 특화되어 있으나, 내부의 복잡한 소켓 통신을 GUI만으로 완벽히 통제할 수는 없기 때문이다.13  
외부의 SIP 제공자(예: Twilio, VoIP.ms 등)로부터 PJSIP 트렁크를 통해 인입된 통화를 AI 파이프라인으로 넘기기 위해, 시스템 관리자는 먼저 SSH를 통해 서버에 접근하여 /etc/asterisk/extensions\_custom.conf 파일을 수정해야 한다.13 Asterisk 다이얼플랜은 통화의 생명주기를 정의하는 논리적 스크립트이며, 이곳에서 AudioSocket() 애플리케이션을 명시적으로 호출한다.  
통화를 연결하기 위한 다이얼플랜의 전형적인 논리 구조는 Answer() 애플리케이션을 통해 채널을 개방하고 오디오 경로를 활성화하는 것으로 시작된다.13 이어서 uuidgen 시스템 명령을 통해 고유 식별자를 생성하여 메모리 변수에 할당한다. 이 UUID는 통화가 지속되는 동안 미들웨어 서버가 수많은 동시 통화 중에서 해당 세션을 고유하게 식별할 수 있도록 돕는 핵심 키(Key) 역할을 수행한다.15 최종적으로 AudioSocket(${UUID}, 127.0.0.1:9092) 형태의 명령이 실행되면, Asterisk 채널은 지정된 IP와 포트에서 대기 중인 Python 미들웨어 서버로 TCP 연결을 수립하고 실시간 오디오 프레임 전송을 개시한다.2  
FreePBX GUI 환경에서는 Admin → Custom Destinations 메뉴를 통해 앞서 작성한 커스텀 다이얼플랜 컨텍스트(예: from-ai-agent,s,1)를 새로운 목적지로 등록한다.18 이후 인바운드 라우팅 메뉴에서 특정 전화번호(DID)로 걸려오는 모든 전화를 이 Custom Destination으로 향하도록 설정하면, 레거시 전화망과 AI 처리 계층 사이의 브리지가 완성된다.13

## **3\. 중간 계층 미들웨어: 실시간 오디오 버퍼링과 음성 활동 감지(VAD)**

Asterisk가 쏟아내는 원시 오디오 데이터를 단순히 텍스트 변환기(STT)로 전달하는 것만으로는 '대화형' AI를 구현할 수 없다. 콜센터 환경에서는 사용자가 발화를 시작하는 시점과 종료하는 시점을 밀리초 단위로 정확하게 파악해야 하며, AI가 응답하는 도중 사용자가 말을 끊고 개입(Barge-in)하는 상황을 우아하게 처리해야 한다. 이를 담당하는 것이 Python 기반의 오케스트레이션 미들웨어이다.

### **3.1. 멀티스레드 TCP 서버 설계 및 오디오 큐 제어**

Python 미들웨어는 socket 라이브러리를 활용하여 0.0.0.0의 네트워크 인터페이스에서 TCP 연결을 대기한다. 대규모 프로덕션 환경에서 발생할 수 있는 동시 통화(Concurrent Calls) 부하를 처리하기 위해, accept()를 통해 새로운 연결이 수립될 때마다 즉시 독립적인 데몬 스레드(Daemon Thread)를 생성하여 클라이언트 통신을 위임하는 비동기적 아키텍처가 요구된다.2 데몬 스레드는 메인 프로세스가 종료될 때 함께 소멸하여 고아(Orphan) 프로세스 발생을 방지하며, 소켓 레벨에서 SO\_REUSEADDR 옵션을 부여하여 서버 재시작 시 바인딩 포트 충돌을 막는다.2  
Asterisk로부터 전송되는 데이터 흐름을 안전하게 관리하기 위해 스레드 내부에서는 상태 추적(State tracking) 로직이 동작한다. 0x01 메시지를 통해 수신된 UUID를 Python 딕셔너리 구조의 키(Key)로 활용하여 세션 인스턴스를 격리하고, 서로 다른 통화 간의 컨텍스트 혼선을 원천 차단한다.20 이후 유입되는 0x10 오디오 프레임들은 즉각적으로 인메모리 바이트 버퍼링 큐(Queue)에 적재되며, 동시에 음성 활동 감지 로직의 평가를 받게 된다.

### **3.2. Silero VAD를 통한 초저지연 발화 감지 메커니즘**

전화망을 통해 들어오는 오디오는 필연적으로 기계적 잡음, 백그라운드 소음, 그리고 사용자의 자연스러운 호흡음 등을 포함한다. 단순한 진폭 에너지(Volume) 임계값을 기준으로 무음과 발화를 구분하려는 시도는 필연적으로 잦은 오작동을 유발하여 응답의 타이밍을 무너뜨린다.21 이러한 문제를 해결하기 위해 미들웨어 파이프라인의 극초반에 딥러닝 기반의 경량화된 음성 활동 감지(VAD, Voice Activity Detection) 에지 모델을 배치한다.  
오픈소스 진영에서 가장 압도적인 성능을 자랑하는 Silero VAD 모델은 이러한 실시간 환경에 최적화되어 있다.1 JIT(Just-In-Time) 컴파일러를 통해 약 2MB 크기로 경량화된 이 모델은 단일 CPU 코어 스레드 환경에서도 20\~30 밀리초(ms) 분량의 오디오 청크를 1ms 이내에 처리해내는 극강의 효율을 보여준다.23 실시간 처리 지수(RTF, Real-time Factor) 측정 결과, AMD CPU 환경에서 Silero VAD는 약 0.004의 RTF를 기록하여 전체 컴퓨팅 리소스의 0.43%만을 점유하는 수준의 극소한 오버헤드를 발생시킨다.24 (이에 더해 Cobra VAD의 경우 RTF 0.005 수준으로 시스템 점유율을 더욱 낮출 수 있으나 범용성 측면에서 Silero VAD가 광범위하게 사용된다 24).  
Python 파이프라인 내부에서 Silero VAD는 VADIterator 또는 직접적인 확률 추론 함수로 구동된다. Asterisk로부터 수신된 바이트 스트림은 numpy.frombuffer를 통해 int16 정수 배열로 변환되고, 다시 float32 형태로 정규화되어 PyTorch 텐서로 변환된 후 모델의 입력으로 주입된다.25  
수학적 관점에서 상태 머신의 논리 구조는 다음과 같이 작동한다. 시간 ![][image1]에 대한 30ms 오디오 청크를 $X(t)$라 하고, Silero 모델을 함수 $f\_{vad}$라 정의할 때, 음성이 존재할 확률 산출식은 ![][image2] 이다.21 임계값(Threshold, 통상적으로 0.5)을 초과하는 ![][image3] 값이 연속된 ![][image4]개의 프레임에서 관측될 경우, 상태 머신은 trigger\_speech\_detected() 이벤트를 발생시키며 버퍼에 오디오를 축적하기 시작한다.21 반대로 확률이 임계값 이하로 떨어지는 상태가 특정 침묵 임계 시간(Silence threshold) 동안 지속되면, trigger\_silence\_detected() 이벤트와 함께 지금까지 축적된 버퍼를 Speech-to-Text (STT) 엔진으로 플러시(Flush)하여 전사를 요청한다.21 이 정밀한 턴 테이킹(Turn-taking) 제어야말로 사용자가 '로봇과 대화한다'는 이질감을 지우고 자연스러운 호흡으로 대화를 이어나가게 하는 핵심이다.

### **3.3. 반향 제거(AEC) 및 개입(Barge-in) 논리의 수학적 구현**

AI 콜센터의 지능을 판단하는 또 다른 중요한 척도는 사용자가 AI의 발언을 중간에 끊고 새로운 지시를 내릴 수 있는 능동적 개입(Barge-in 또는 Interruption) 능력이다.27 사용자가 개입을 시도할 때 시스템이 이를 인식하지 못하면, 통화자는 시스템의 일방적인 응답을 끝까지 들어야 하는 구조적 한계에 부딪힌다.28 AudioSocket 통신 환경에서 이 기능을 구현하기 위해서는 미들웨어 레벨에서의 복잡한 버퍼 정렬(Buffer Alignment)과 반향 제거(AEC, Acoustic Echo Cancellation) 알고리즘이 결합되어야 한다.1  
AI가 생성한 Text-to-Speech (TTS) 오디오가 Asterisk를 거쳐 사용자 전화기 스피커로 출력되는 순간, 해당 소리는 전화기의 마이크를 타고 다시 Asterisk를 거쳐 미들웨어 서버로 역유입된다. 이를 제거하지 않고 Silero VAD에 입력하면, AI는 자신이 생성한 음성을 사용자의 새로운 발화로 오인하여 혼란에 빠지게 된다. 이를 방지하기 위해 미들웨어는 TTS 오디오 데이터를 소켓으로 전송함과 동시에 내부 링 버퍼(Ring Buffer)에 시간의 역순으로 저장한다.1  
유입되는 마이크 오디오 $y(t)$와 과거 전송된 TTS 오디오 이력 ![][image5] 사이의 상호 연관성을 수학적 교차 상관(Cross-correlation) 기법으로 분석하여 네트워크와 음향 환경에 의해 발생한 밀리초 단위의 정확한 지연 시간(Delay time) ![][image6]를 도출한다.1 이 지연 시간을 바탕으로 동기화된 두 신호는 WebRTC AEC 모듈과 같은 디지털 필터로 전달되며, ![][image7] 연산(![][image8]는 임펄스 응답 추정치)을 거쳐 반향 에코가 완전히 감쇄된 순수 사용자 발화 신호만을 추출해낸다.1  
순수한 사용자 신호가 Silero VAD를 통과하여 실제 발화로 판정(Speech detected)되는 순간, 시스템 내부의 ConversationCoordinator 모듈은 즉시 3단계 강제 개입 루틴을 병렬로 실행한다.1

1. 진행 중이던 TTS 큐(Queue)의 재생을 즉각 정지한다.  
2. Asterisk로 향하는 AudioSocket TCP 출력 버퍼에 남아있는 오디오 찌꺼기를 강제로 플러시(Flush)하여 침묵을 확보한다.  
3. 현재 처리를 담당하는 LLM 혹은 Hermes Agent 세션에 "사용자에 의해 개입(Interruption)이 발생했음"을 알리는 상태 시그널을 전달하고, 생성 중이던 컨텍스트를 즉시 폐기시킨다.

이러한 정교한 다중 스레드 동기화 기술 덕분에 사용자는 "그게 아니라요...", "아까 그 메뉴 다시 말해주세요"와 같이 인간 상담원에게 하듯 즉각적으로 대화를 제어할 수 있게 된다.

## **4\. 인지 및 추론 계층: Hermes Agent의 아키텍처와 연동 방안**

오디오 파이프라인이 정제된 텍스트(STT 결과물)를 생성해 내면, 이를 분석하고 행동을 결정하며 최종 응답 문장을 만들어내는 두뇌 역할은 Hermes Agent가 담당한다. 단순한 텍스트 챗봇 프레임워크나 일회성 API 호출 스크립트와 비교할 때, Nous Research가 오픈소스로 공개한 Hermes Agent는 독립적인 자아(Self)를 유지하고 도구를 자율적으로 사용하는 영구적 컴퓨팅 노드(Persistent computing node)로서 차별화된 위상을 갖는다.5

### **4.1. Hermes Agent의 아키텍처 및 코어 엔진 특성**

Hermes Agent는 터미널 인터페이스(TUI), 메신저 플랫폼 연동(Discord, Telegram), 그리고 외부 API 노출까지 다양한 입출력 경로를 지원하지만, 시스템의 가장 깊은 곳에서는 run\_agent.py 스크립트 내부에 정의된 단일 AIAgent 클래스가 모든 로직의 중심축을 형성한다.9 프로세스 모델 측면에서 볼 때, 사용자가 접하는 화면이나 인터페이스는 TypeScript나 Node.js로 작성된 렌더러에 불과하며, 실제 세션 관리, 도구 호출, 모델 통신을 포함하는 핵심 런타임은 Python 게이트웨이 영역에서 완전한 통제권을 쥐고 작동한다.30  
이 프레임워크가 AI 콜센터 시나리오에서 독보적인 가치를 제공하는 이유는 크게 세 가지 아키텍처적 특성에 기인한다.  
첫째, 복합적이고 영구적인 메모리 계층(Multi-layer Persistent Memory)의 존재이다. Hermes Agent는 세션이 종료된 후에도 과거의 대화 이력을 휘발시키지 않는다. 시스템 내부에는 SQLite 기반의 FTS5(Full-Text Search) 데이터베이스가 내장되어 있어, 새로운 대화가 시작될 때마다 과거 수 주 전의 수만 건의 세션 데이터를 빠르게 스캔하고 관련된 문맥을 LLM의 요약(Summarization)과 함께 현재 프롬프트로 주입한다.8 더불어 Honcho 다이얼렉틱(Dialectic) 사용자 모델링 기술을 활용하여, 특정 고객이 선호하는 응대 방식이나 과거의 주문 내역 등을 USER.md 파일에 기록하고, 상담 환경에 대한 팩트와 시스템 설정을 MEMORY.md 파일에 저장하여 매 세션 시작 시 시스템 프롬프트에 병합한다.8  
둘째, 도구 제어 및 자가 발전형 스킬(Self-evolving Skills) 파이프라인이다. Hermes Agent는 단순히 외부 API를 호출하는 수준을 넘어, Agentskills.io 오픈 표준을 호환하며 자율적으로 행동 패턴을 구조화한다.6 5단계 이상의 복잡한 도구 호출(예: 데이터베이스 조회 후 이메일 발송, 이후 티켓 상태 업데이트)이 성공적으로 완료되면, 에이전트는 백그라운드에서 이 절차를 분석하여 마크다운(Markdown) 기반의 스킬 문서(Skill Document)를 스스로 작성한다.6 다음번 동일한 요청이 인입될 때 에이전트는 처음부터 해결책을 탐색하는 대신 해당 스킬 문서를 로드하여 즉시 실행에 옮긴다. 이 스킬들은 GEPA(Generative Evolutionary Process Automation)라는 자체 진화 엔진을 통해 오프라인 환경에서 검증되고 최적화된다.9  
셋째, 안전한 격리 환경에서의 실제 샌드박싱(Real Sandboxing) 능력이다. 에이전트가 코드를 실행하거나 시스템 명령을 내릴 때, 이는 단순히 메인 호스트 OS를 직접 건드리는 것이 아니다. 로컬 환경뿐만 아니라 Docker, SSH, Singularity, Vercel Sandbox, 그리고 서버리스 컨테이너 인프라인 Modal과 Daytona 등 총 7가지의 다양한 터미널 백엔드에서 격리된 상태로 서브 에이전트(Sub-agent)를 파생시켜 작업을 위임할 수 있다.7 이는 보안이 생명인 콜센터 환경에서 치명적인 시스템 명령어 오류나 악의적인 프롬프트 인젝션을 물리적으로 차단하는 강력한 방패가 된다.

### **4.2. Telephony 미들웨어와의 결합: 두 가지 연동 전략**

위와 같은 강력한 두뇌를 가진 Hermes Agent를 Asterisk의 AudioSocket 미들웨어와 결합하기 위해서는 데이터 교환을 위한 인터페이스 구조를 확립해야 한다. 개발 환경과 프로덕션 규모에 따라 크게 두 가지 연동 전략을 선택할 수 있다.

| 연동 전략 | 아키텍처 및 구현 방식 세부 | 프로덕션 환경에서의 장단점 분석 |
| :---- | :---- | :---- |
| **Python 라이브러리 직접 임베딩 (SDK 방식)** | AudioSocket을 처리하는 동일한 Python 프로세스 메모리 공간 내에서 from run\_agent import AIAgent 구문을 통해 에이전트 인스턴스를 직접 생성한다. 텍스트 전달 및 결과 회수는 agent.chat(transcription) 형태의 함수 직접 호출로 이루어진다. | 프로세스 간 통신(IPC)이나 네트워크 오버헤드가 전혀 발생하지 않아 \*\*극단적인 최저 지연 시간(Ultra-low latency)\*\*을 달성할 수 있다. 단, 로깅과 터미널 출력이 겹치는 것을 막기 위해 반드시 quiet\_mode=True 플래그를 설정해야 한다. 분산 스케일아웃이 어려워 단일 서버 모델에 적합하다.32 |
| **OpenAI 호환 API Server 연동 (분산 네트워크 방식)** | Hermes Agent를 8642 포트에서 수신 대기하는 HTTP API 서버 모드로 구동한다(API\_SERVER\_ENABLED=true). AudioSocket 미들웨어는 curl이나 Python requests 라이브러리를 통해 표준 OpenAI /v1/chat/completions REST 요청을 이 서버로 전송한다. | 텔레포니 엣지 서버와 GPU 가속을 활용하는 AI 추론 서버를 물리적으로 완벽히 분리할 수 있다. Open WebUI 등 다른 프론트엔드 시스템과의 다중 공유가 가능하며, Tailscale과 같은 VPN을 결합하여(tailscale serve \--bg 8642\) 원격 보안 접속 환경을 구성하기 용이하다. 단, HTTP 헤더 파싱 및 네트워크 지연이 추가로 발생한다.33 |

API Server 연동 방식을 선택할 경우, 실시간 응답 체감을 극대화하기 위해 서버단 발송(SSE, Server-Sent Events) 기반의 스트리밍 모드를 활성화하는 것이 필수적이다. 이를 통해 Hermes Agent가 도구(Tool)를 활용하여 데이터베이스를 조회하거나 웹 검색을 수행하는 등 중간 과정에서 소요되는 시간을 "잠시만 기다려주세요, 정보를 확인 중입니다"와 같은 사전 버퍼링 응답으로 매끄럽게 연결할 수 있다.33  
다만, API 연동 시 OpenAI Python SDK의 내부적인 버그, 특히 Codex 엔드포인트 등을 사용할 때 응답의 response.output 필드가 null로 반환되어 NoneType object is not iterable 에러가 발생하며 프로세스가 중단되는 크래시(Crash) 현상에 각별히 유의해야 한다. 이를 방지하기 위해 미들웨어 시스템 관리자는 환경 변수에 설정된 가상환경 디렉토리(\~/.hermes/hermes-agent/venv) 내부의 \_responses.py 파일을 sed 명령어를 통해 명시적으로 패치(for output in (response.output or):)하고, codex.py 트랜스포트 계층에서 도구 페이로드가 유효할 때만 처리되도록 전처리 스크립트를 적용해야만 프로덕션 환경의 안정성을 확보할 수 있다.38

### **4.3. 기존 오픈소스 AI 콜센터 프레임워크 아키텍처 비교 (AVA 및 AVR)**

통신 인프라와 AI를 백지상태에서 직접 결합하는 수고를 덜기 위해, 현재 오픈소스 커뮤니티에서는 이 두 세계를 연결하는 턴키(Turn-key) 방식의 브리지 프레임워크들이 활발히 개발되고 있다. 대표적으로 hkjarral이 주도하는 AVA-AI-Voice-Agent-for-Asterisk와 Giuseppe Careri가 이끄는 AgentVoiceResponse (AVR) 프로젝트를 들 수 있다. 이 프로젝트들의 아키텍처를 분석하여 Hermes Agent 연계 시 필요한 구조적 통찰을 얻을 수 있다.  
AVA (Asterisk AI Voice Agent) 프로젝트는 엔터프라이즈 수준의 확장이 가능한 모듈형 컨테이너 아키텍처를 채택하고 있다.39 이 시스템은 OpenAI Realtime API와 같은 '모놀리식(Monolithic)' 종단간 모델 처리 방식뿐만 아니라, 로컬에 구축된 STT 엔진과 외부 클라우드 LLM을 혼합하는 '하이브리드(Hybrid)' 파이프라인을 자유롭게 구성할 수 있는 강력한 유연성을 제공한다.39 오디오 전송 계층에 있어서도 단순한 AudioSocket (TCP 포트 8090\) 뿐만 아니라, 대규모 클러스터 배포에 유리하고 18080 포트를 통해 ![][image9]\-law나 PCM16과 같은 다양한 코덱을 지원하는 ExternalMedia RTP (Real-time Transport Protocol) 방식을 기본 설정으로 제공한다.41 관리자는 ./preflight.sh 스크립트를 통해 보안 JWT 토큰을 자동 생성하고, docker compose up 단일 명령어로 관리자용 UI와 AI 엔진을 동시에 구동하여 5분 만에 통화 가능한 시스템을 구축할 수 있다.39  
한편, AgentVoiceResponse (AVR) 프레임워크는 FreePBX, VitalPBX, Vicidial 등 다양한 레거시 교환기 인터페이스와의 범용적인 호환성을 최우선 목표로 삼는다.15 AVR은 Python 기반의 백엔드와 Asterisk 18 이상의 AudioSocket 통신을 주력으로 사용하며, 앞서 설명한 Silero VAD 기반의 버퍼 정렬 및 개입(Barge-in) 메커니즘이 코드베이스 내에 가장 훌륭하게 구현되어 있는 사례 중 하나이다.1 인프라 저장소(avr-infra)를 통해 코어, ASR, LLM, TTS 서비스가 각각의 도커 컨테이너로 독립되어 구동되며, 실시간 모니터링 대시보드와 통화 품질 통계를 위한 프로메테우스(Prometheus) 게이지가 촘촘히 연동되어 있다.19  
이러한 선행 프레임워크의 존재는 우리가 Hermes Agent를 연동할 때 텔레포니 계층부터 새로 개발할 필요 없이, AVA나 AVR의 LLM 처리 모듈 부분(플러그인)만을 교체하여 Hermes Agent의 API Server 포트(8642)를 바라보도록 구성함으로써 개발 공수를 기하급수적으로 단축할 수 있음을 시사한다.

## **5\. 결합을 통한 시너지 창출: 제안하는 MVP(Minimum Viable Product) 모델 3선**

Asterisk의 견고하고 범용적인 텔레포니 라우팅 엔진, AudioSocket을 통한 실시간 원시 오디오 스트리밍 파이프라인, 그리고 Hermes Agent가 보유한 영구적 메모리와 자율적 도구 활용 능력이 결합되면, 기존의 단순 질의응답 챗봇 수준을 아득히 뛰어넘는 새로운 차원의 비즈니스 통신 모델을 창출할 수 있다. 다음은 이 기술 스택을 활용하여 신속하게 시장의 문제를 해결하고 비즈니스 가치를 입증할 수 있는 세 가지 혁신적인 최소 기능 제품(MVP) 프로젝트 설계안이다.

### **5.1. MVP 프로젝트 1: 도구 제어 기반 자율형 IT 헬프데스크 시스템 (Tool-Driven Autonomous IT Support Agent)**

**1\) 비즈니스 맥락 및 한계 돌파:**  
기존 기업 내부망이나 B2B 솔루션 제공업체에서 운영하는 1차 IT 기술 지원 콜센터는 주로 매뉴얼을 낭독하거나 단순히 고객의 불만 사항을 접수하여 엔지니어에게 티켓을 이관하는 단방향 역할에 머물렀다. 이 MVP는 음성을 인식하는 것을 넘어 대화 도중에 고객 시스템의 상태를 실시간으로 진단하고 원격 명령을 통해 문제를 직접 해결(Action)하는 완전 자율형 IT 헬프데스크 에이전트를 구축하는 것을 목표로 한다.  
**2\) 시스템 작동 메커니즘 및 상세 흐름:**

* **인바운드 오디오 파이프라인 가동:** 장애를 겪는 고객이 헬프데스크 전화번호로 전화를 발신하면, FreePBX 트렁크 라우팅 정책에 따라 extensions\_custom.conf에 정의된 Custom Destination으로 연결된다. Asterisk는 즉시 통화에 고유한 UUID를 할당하고 AudioSocket TCP 서버로 음성 프레임을 송출하며, 미들웨어의 Silero VAD가 고객의 첫 발화를 포착한다.  
* **문맥 파악 및 도구 호출 계획 수립:** 고객이 "오늘 아침부터 결제 웹 서버 접속이 자꾸 타임아웃됩니다"라고 음성으로 증상을 설명하면, 이 텍스트는 내부 네트워크를 통해 8642 포트에서 대기 중인 Hermes API Server로 전달된다. Hermes Agent는 사전에 시스템 프롬프트에 주입된 서버 인프라 매핑 정보(MEMORY.md)를 바탕으로 결제 서버의 IP를 인지하고 장애 진단 계획을 수립한다.  
* **MCP 및 RPC를 통한 격리된 코드 실행 (Real Sandboxing):** Hermes Agent는 즉시 내장된 터미널 도구나 외부 데이터베이스와 연결된 Model Context Protocol (MCP) 플러그인을 활용한다.8 에이전트 내부에 포함된 hermes\_tools 모듈을 통해 ping, curl 시스템 명령어, 혹은 Nginx 에러 로그를 grep으로 분석하는 Python 스크립트를 스스로 작성한다.46 작성된 스크립트는 메인 프로세스와 분리된 유닉스 도메인 소켓을 통해 RPC(Remote Procedure Call) 통신을 수행하며, 자식 프로세스에서 안전하게 실행된다.46  
* **데이터 분석 및 자율적 문제 해결:** 에이전트는 로그 분석 결과 메모리 누수(OOM) 현상을 발견하면, 권한이 부여된 경우 컨테이너 재시작 명령을 직접 백그라운드에서 실행한다.  
* **음성 피드백 및 스킬 자기 진화:** 문제 해결이 완료되면 에이전트는 "결제 서버의 메모리 초과 현상을 확인하여, 웹 서비스를 긴급 재시작 조치했습니다. 현재 접속이 원활한지 다시 확인해 주시겠습니까?"라는 자연어 텍스트를 생성하여 TTS를 통해 송출한다. 이 일련의 복잡한 진단 및 조치 과정은 세션 종료 후 GEPA 진화 엔진에 의해 분석되어 '결제 서버 타임아웃 장애 대처 스킬'이라는 마크다운 문서로 영구 등록되며, 향후 유사 장애 발생 시 처리 속도를 기하급수적으로 단축시킨다.8

### **5.2. MVP 프로젝트 2: 장기 기억 및 스케줄링 연동 선제적 아웃바운드 영업/예약 컨시어지 (Proactive Outbound Sales & Appointment Concierge)**

**1\) 비즈니스 맥락 및 한계 돌파:**  
전통적인 콜센터 시스템은 인바운드 처리에 특화되어 있거나, 무작위로 전화를 걸어 녹음된 음성을 재생하는 스팸성 오토다이얼러(Autodialer)에 의존해왔다. 이 MVP는 고객이 전화를 걸어오기를 기다리지 않고, 에이전트가 고객의 과거 맥락(Context)과 개인화된 정보를 완벽히 숙지한 상태에서 지정된 조건이나 시간에 먼저 전화를 걸어 대화를 주도하는 능동적 비서 서비스를 제공한다. 의료기관의 예약 부도(No-show) 방지 리콜, VIP 고객 대상 맞춤형 프로모션, 자동차 서비스 센터의 정기 점검 안내 등에 폭넓게 활용할 수 있다.  
**2\) 시스템 작동 메커니즘 및 상세 흐름:**

* **자연어 기반 크론(Cron) 스케줄링 등록:** 관리자나 영업 사원이 메신저(Telegram, Discord)를 통해 Hermes Agent에게 "내일 오전 10시에 VIP 고객 리스트를 조회해서, 최근 6개월간 방문이 없었던 고객들에게 피부과 정기 검진 혜택 안내 전화를 걸어줘"라고 지시한다. Hermes Agent 내부에 내장된 크론 스케줄러가 이 자연어 명령을 해석하여 백그라운드 무인 자동화 태스크(Unattended automations)로 등록한다.7  
* **ARI (Asterisk REST Interface)를 활용한 콜 발생(Origination):** 스케줄된 시각이 도래하면, 서브 에이전트가 작동하여 사내 CRM 데이터베이스(또는 연동된 MCP 데이터소스)에서 대상 전화번호를 추출한다. 이후 에이전트는 내부 통신망을 통해 Asterisk 서버의 HTTP API 엔진인 ARI의 /channels 엔드포인트로 POST 요청을 전송한다.10 *(예시: 통신사 트렁크를 통해 010-1234-5678 번호로 전화를 발신하고, 고객이 전화를 받으면 내부의 from-ai-agent 다이얼플랜으로 통화를 이동시키도록 지시)*  
* **AudioSocket 세션 성립 및 기억 호출:** 고객이 수화기를 드는 순간 Asterisk는 통화를 AudioSocket 애플리케이션으로 브릿지(Bridge)한다. 이 때 미들웨어를 통해 Hermes Agent로 연결이 수립되며, 에이전트는 FTS5 SQLite 검색을 통해 해당 고객과의 과거 대화 이력(예: "지난번 통화에서 금요일 오후를 선호한다고 기록됨")을 즉시 회상하여 프롬프트에 주입한다.8  
* **선제적이고 개인화된 양방향 대화 전개:** 에이전트는 "안녕하세요 김고객님, 지난 봄에 방문해주시고 오랜만에 연락드립니다. 이번에 VIP 전용 혜택이 런칭되었는데, 평소 선호하시던 금요일 오후 시간대로 안내해 드릴까요?"라며 인간 상담원과 구분할 수 없는 고도의 맥락 기반 대화를 전개한다. 고객의 대답에 따라 실시간으로 캘린더 데이터베이스를 업데이트하고 예약을 확정 짓는다.

### **5.3. MVP 프로젝트 3: 옴니채널 환경의 사내 VIP 전담 퍼스널 AI 비서 (Omnichannel PBX Extension Assistant)**

**1\) 비즈니스 맥락 및 한계 돌파:**  
현대 비즈니스 환경에서 업무 지시는 메신저 텍스트, 이메일, 그리고 음성 통화 등 다양한 채널로 파편화되어 이루어진다. 이 MVP는 기업의 Asterisk PBX 네트워크 내에 특정 내선 번호(예: 5001번)를 할당받은 'AI 비서'를 구현하여, 모바일 메신저(Telegram, WhatsApp)와 책상 위의 사내 유선 전화기 사이의 장벽을 완전히 무너뜨리는 것을 목표로 한다.  
**2\) 시스템 작동 메커니즘 및 상세 흐름:**

* **크로스 플랫폼(Cross-platform) 지속성 유지:** 한 명의 임원(VIP)에게 배정된 단일 Hermes Agent 인스턴스는 백엔드에 위치하며 상태를 영구적으로 보존한다. 임원이 외근 중일 때 Telegram을 통해 텍스트나 보이스 버블(Opus 포맷)로 "오늘 오후 회의 자료 좀 정리해서 이메일로 보내놔"라고 지시하면, 이 내용은 에이전트의 중심 히스토리에 기록되고 즉시 업무가 수행된다.48  
* **PBX 내선 번호 연계 (VitalPBX / FreePBX):** 사무실에 복귀한 임원이 복잡한 논의를 위해 수화기를 들고 사내 내선 번호 5001번을 다이얼한다. 이 번호는 VitalPBX 또는 FreePBX의 Custom Application 라우팅 룰(extensions\_\_90-avr.conf 등)에 의해 AudioSocket을 거쳐 앞서 메시지를 주고받았던 바로 그 동일한 Hermes Agent 인스턴스로 연결된다.15  
* **연속적인 문맥을 가진 실시간 음성 상호작용:** 에이전트는 전화를 받자마자 "네, 전무님. 조금 전 텔레그램으로 지시하신 자료는 송부 완료했습니다. 회의와 관련해 추가로 검토하실 내용이 있으신가요?"라고 먼저 묻는다. 임원이 전화기를 통해 여러 지시를 내리거나 말을 더듬고 수정하더라도, 앞서 설명한 VAD와 반향 제거(AEC) 파이프라인이 개입(Barge-in)을 정확히 처리하여 쾌적한 논의를 보장한다.1  
* **디스코드 Voice Channel (VC) 및 LiveKit WebRTC 하이브리드 확장:** 만약 팀원들과의 화상 회의나 협업 화면이 필요한 상태라면, 에이전트는 Asterisk 전화망을 넘어서 디스코드의 음성 채널이나 브라우저 기반의 LiveKit/WebRTC 환경으로 매끄럽게 넘어와 실시간 대화를 이어갈 수 있다. 이를 위해 voice: record\_mode: "toggle" 설정이나 백그라운드의 보이스 오케스트레이터 계층이 활용되며, 동일한 두뇌(Hermes)를 바탕으로 Home Assistant 제어나 파일 인스펙션 등 다양한 도구를 전화와 메신저 양방향에서 차별 없이 통제할 수 있게 된다.50

## **6\. 프로덕션 배포 시 핵심 고려사항 및 모델 최적화 전략**

앞서 제시한 세 가지 MVP 모델을 성공적인 상용화(Production-grade) 단계로 끌어올리기 위해서는 네트워크 지연, 인프라 비용, 프라이버시 보호라는 세 가지의 현실적인 장벽을 넘어서야 한다.  
첫째, 거대 자본이 투입된 클라우드 LLM(예: GPT-4, Claude)에만 의존하는 아키텍처는 통화량이 증가할수록 트래픽 비용이 기하급수적으로 상승하며, API 호출 지연에 의해 통화의 리듬이 끊기는 치명적인 문제를 안고 있다. 실시간 음성 통화 환경에서 인간은 500ms에서 800ms 이상의 침묵이 이어지면 시스템의 오류로 인식하기 시작한다. 이를 해결하기 위해 프로덕션 환경에서는 엣지 로컬(Local) 서버를 적극 활용하는 하이브리드 파이프라인 구성이 권장된다. 예를 들어 음성 텍스트 변환(STT)과 합성(TTS)은 로컬의 Vosk, Whisper, 또는 Piper 모델을 활용하고, 논리 추론(LLM)에 한해서만 외부 클라우드를 타거나 그마저도 Unsloth 기술로 최적화된 Qwen3.6-27B-GGUF, Nvidia Nemotron, 혹은 초소형 모델인 Phi 4 Mini (2.5GB 수준)를 로컬 GPU 서버에 올려 운영하는 방식이다.37 이러한 프라이버시 우선(Privacy-first) 아키텍처는 금융 및 의료 등 고객의 민감한 통화 음성이 외부 클라우드로 유출되는 것을 차단하는 강력한 무기가 된다.39  
둘째, NemoClaw 및 NVIDIA 인프라를 통한 컴퓨팅 가속이다. 실시간 상호작용의 부하를 견디기 위해, Hermes Agent는 일반적인 데스크톱이나 CPU 환경을 넘어 NVIDIA RTX PRO 워크스테이션이나 DGX Spark와 같은 엔터프라이즈 하드웨어와 완벽한 궁합을 보여준다. NEMOCLAW\_AGENT=hermes 설정을 통해 샌드박스를 구축하고 하드웨어 가속의 이점을 극대화하면(Local AI Agent Capabilities Accelerated), 다수의 동시 통화가 유입되더라도 밀리초 단위의 지연 속도를 꾸준히 유지할 수 있다.6

## **7\. 결론**

오랫동안 통신 시장의 근간을 이루었던 Asterisk와 FreePBX는 AudioSocket 프로토콜이라는 혁신적 매개체를 통해 폐쇄적인 전화망 생태계를 벗어나 최첨단 인공지능 세계와 소통하는 완벽한 게이트웨이로 재탄생하였다. 동시에 단순한 질의응답을 넘어 장기적인 메모리를 유지하고 스스로 도구를 제작하며 진화하는 Hermes Agent의 등장으로, 인지 능력과 행동 능력을 두루 갖춘 실시간 양방향 콜센터의 구축은 더 이상 이론적 구상에 머물지 않는다.  
본 연구 보고서는 전화망에서 인입된 원시 오디오 신호가 TCP 소켓을 타고 미들웨어로 진입하여 VAD와 AEC 기술을 거쳐 순수 발화 데이터로 정제된 뒤, Hermes Agent의 강력한 추론 파이프라인과 FTS5 기반의 세션 메모리에 주입되기까지의 모든 기술적 기저를 수학적이고 구조적인 관점에서 규명하였다. 나아가 이 통합 아키텍처를 기반으로 설계된 세 가지 MVP 모델—자율형 IT 헬프데스크, 능동형 아웃바운드 영업 비서, 옴니채널 사내 VIP 비서—는 단순한 자동화를 넘어 기업의 생산성과 고객 경험을 파괴적으로 혁신할 수 있는 실증적 청사진을 제시한다. 이 기술 스택이 성숙함에 따라, 향후 기업의 텔레포니 인프라는 전화를 '받아주는' 단순한 접점이 아니라, 데이터를 '기억'하고 문제를 '해결'하며 스스로 '진화'하는 가장 능동적이고 지능적인 핵심 비즈니스 자산으로 자리매김할 것이다.

#### **참고 자료**

1. How We Solved Asterisk AudioSocket Barge-In for AI Voice Bots, 5월 28, 2026에 액세스, [https://www.weblineglobal.com/blog/asterisk-audiosocket-barge-in-fix-ai-voicebots/](https://www.weblineglobal.com/blog/asterisk-audiosocket-barge-in-fix-ai-voicebots/)  
2. Real-Time AI Voice Agents with Asterisk AudioSocket: Build Conversational Telephony Systems in Python | by Shubhanshu Tiwari | Medium, 5월 28, 2026에 액세스, [https://medium.com/@shubhanshutiwari74156/real-time-ai-voice-agents-with-asterisk-audiosocket-build-conversational-telephony-systems-in-4768a7a80a76](https://medium.com/@shubhanshutiwari74156/real-time-ai-voice-agents-with-asterisk-audiosocket-build-conversational-telephony-systems-in-4768a7a80a76)  
3. AudioSocket \- Asterisk Documentation, 5월 28, 2026에 액세스, [https://docs.asterisk.org/Configuration/Channel-Drivers/AudioSocket/](https://docs.asterisk.org/Configuration/Channel-Drivers/AudioSocket/)  
4. AudioSocket \- Asterisk Documentation, 5월 28, 2026에 액세스, [https://docs.asterisk.org/Latest\_API/API\_Documentation/Dialplan\_Applications/AudioSocket/](https://docs.asterisk.org/Latest_API/API_Documentation/Dialplan_Applications/AudioSocket/)  
5. Hermes Agent NEW Desktop App \- The 24/7 Self-Evolving AI Agent\!, 5월 28, 2026에 액세스, [https://www.youtube.com/watch?v=YBp\_PXBbe80](https://www.youtube.com/watch?v=YBp_PXBbe80)  
6. Hermes Unlocks Self-Improving AI Agents, Powered by NVIDIA RTX PCs and DGX Spark, 5월 28, 2026에 액세스, [https://blogs.nvidia.com/blog/rtx-ai-garage-hermes-agent-dgx-spark/](https://blogs.nvidia.com/blog/rtx-ai-garage-hermes-agent-dgx-spark/)  
7. Hermes Agent — The Agent That Grows With You | Nous Research, 5월 28, 2026에 액세스, [https://hermes-agent.nousresearch.com/](https://hermes-agent.nousresearch.com/)  
8. Hermes Agent: A Self-Improving AI Agent That Runs Anywhere \- DEV Community, 5월 28, 2026에 액세스, [https://dev.to/arshtechpro/hermes-agent-a-self-improving-ai-agent-that-runs-anywhere-2b7d](https://dev.to/arshtechpro/hermes-agent-a-self-improving-ai-agent-that-runs-anywhere-2b7d)  
9. Hermes Agent Masterclass \- Daily Dose of Data Science, 5월 28, 2026에 액세스, [https://www.dailydoseofds.com/p/hermes-agent-masterclass/](https://www.dailydoseofds.com/p/hermes-agent-masterclass/)  
10. Get real-time audio stream from asterisk, 5월 28, 2026에 액세스, [https://community.asterisk.org/t/get-real-time-audio-stream-from-asterisk/78651](https://community.asterisk.org/t/get-real-time-audio-stream-from-asterisk/78651)  
11. silentindark/audiosocket\_server: Asterisk AudioSocket server in Python \- GitHub, 5월 28, 2026에 액세스, [https://github.com/silentindark/audiosocket\_server](https://github.com/silentindark/audiosocket_server)  
12. AudioSocket with GSM format \- Asterisk Community, 5월 28, 2026에 액세스, [https://community.asterisk.org/t/audiosocket-with-gsm-format/88159](https://community.asterisk.org/t/audiosocket-with-gsm-format/88159)  
13. What Is Stasis in Asterisk ARI? How Dialplan Hands Control to Your App \- MYLINEHUB, 5월 28, 2026에 액세스, [https://mylinehub.com/articles/what-is-stasis-in-asterisk-ari](https://mylinehub.com/articles/what-is-stasis-in-asterisk-ari)  
14. AVA-AI-Voice-Agent-for-Asterisk/docs/FreePBX-Integration-Guide.md at main \- GitHub, 5월 28, 2026에 액세스, [https://github.com/hkjarral/Asterisk-AI-Voice-Agent/blob/main/docs/FreePBX-Integration-Guide.md](https://github.com/hkjarral/Asterisk-AI-Voice-Agent/blob/main/docs/FreePBX-Integration-Guide.md)  
15. Integrating VitalPBX with AVR | Agent Voice Response (AVR) \- WIKI, 5월 28, 2026에 액세스, [https://wiki.agentvoiceresponse.com/en/integrating-vitalpbx-with-avr](https://wiki.agentvoiceresponse.com/en/integrating-vitalpbx-with-avr)  
16. About Audio socket \- Asterisk Community, 5월 28, 2026에 액세스, [https://community.asterisk.org/t/about-audio-socket/110712](https://community.asterisk.org/t/about-audio-socket/110712)  
17. Enabling barge in with audiosocket connection between asterisk and python server, 5월 28, 2026에 액세스, [https://stackoverflow.com/questions/79942879/enabling-barge-in-with-audiosocket-connection-between-asterisk-and-python-server](https://stackoverflow.com/questions/79942879/enabling-barge-in-with-audiosocket-connection-between-asterisk-and-python-server)  
18. Using AVR with FreePBX | Agent Voice Response (AVR) \- WIKI, 5월 28, 2026에 액세스, [https://wiki.agentvoiceresponse.com/en/using-avr-with-freepbx](https://wiki.agentvoiceresponse.com/en/using-avr-with-freepbx)  
19. AVA-AI-Voice-Agent-for-Asterisk/docs/contributing/architecture-deep-dive.md at main, 5월 28, 2026에 액세스, [https://github.com/hkjarral/Asterisk-AI-Voice-Agent/blob/main/docs/contributing/architecture-deep-dive.md](https://github.com/hkjarral/Asterisk-AI-Voice-Agent/blob/main/docs/contributing/architecture-deep-dive.md)  
20. How to pass Asterisk CALL\_UUID from API server to Python AudioSocket app?, 5월 28, 2026에 액세스, [https://community.asterisk.org/t/how-to-pass-asterisk-call-uuid-from-api-server-to-python-audiosocket-app/110163](https://community.asterisk.org/t/how-to-pass-asterisk-call-uuid-from-api-server-to-python-audiosocket-app/110163)  
21. Using 'from silero\_vad import load\_silero\_vad' in Python \- Rajat Pandit, 5월 28, 2026에 액세스, [https://rajatpandit.com/agentic-ai/real-time-audio-vad/](https://rajatpandit.com/agentic-ai/real-time-audio-vad/)  
22. Agent Voice Response (AVR) \- GitHub, 5월 28, 2026에 액세스, [https://github.com/agentvoiceresponse](https://github.com/agentvoiceresponse)  
23. Silero VAD: pre-trained enterprise-grade Voice Activity Detector \- GitHub, 5월 28, 2026에 액세스, [https://github.com/snakers4/silero-vad](https://github.com/snakers4/silero-vad)  
24. Voice Activity Detection (VAD): The Complete 2026 Guide to Speech Detection \- Picovoice, 5월 28, 2026에 액세스, [https://picovoice.ai/blog/complete-guide-voice-activity-detection-vad/](https://picovoice.ai/blog/complete-guide-voice-activity-detection-vad/)  
25. pyaudio-streaming-examples.ipynb \- silero-vad \- GitHub, 5월 28, 2026에 액세스, [https://github.com/snakers4/silero-vad/blob/master/examples/pyaudio-streaming/pyaudio-streaming-examples.ipynb](https://github.com/snakers4/silero-vad/blob/master/examples/pyaudio-streaming/pyaudio-streaming-examples.ipynb)  
26. How can I do real-time voice activity detection in Python? \- Stack Overflow, 5월 28, 2026에 액세스, [https://stackoverflow.com/questions/60832201/how-can-i-do-real-time-voice-activity-detection-in-python](https://stackoverflow.com/questions/60832201/how-can-i-do-real-time-voice-activity-detection-in-python)  
27. AstriCon 2025: Conversational AI – Real-Time Voice Interaction with Asterisk Audiosocket, 5월 28, 2026에 액세스, [https://www.youtube.com/watch?v=rblw8y\_BVec](https://www.youtube.com/watch?v=rblw8y_BVec)  
28. Enabling barge in with audiosocket connection between asterisk and python server, 5월 28, 2026에 액세스, [https://community.asterisk.org/t/enabling-barge-in-with-audiosocket-connection-between-asterisk-and-python-server/112943](https://community.asterisk.org/t/enabling-barge-in-with-audiosocket-connection-between-asterisk-and-python-server/112943)  
29. Hermes Agent v0.14 Reference: Foundation Release \+ Proxy \+ SuperGrok \- Blake Crosley, 5월 28, 2026에 액세스, [https://blakecrosley.com/guides/hermes](https://blakecrosley.com/guides/hermes)  
30. hermes-agent/AGENTS.md at main · NousResearch/hermes-agent \- GitHub, 5월 28, 2026에 액세스, [https://github.com/NousResearch/hermes-agent/blob/main/AGENTS.md](https://github.com/NousResearch/hermes-agent/blob/main/AGENTS.md)  
31. NousResearch/hermes-agent: The agent that grows with you \- GitHub, 5월 28, 2026에 액세스, [https://github.com/nousresearch/hermes-agent](https://github.com/nousresearch/hermes-agent)  
32. Using Hermes as a Python Library, 5월 28, 2026에 액세스, [https://hermes-agent.nousresearch.com/docs/guides/python-library](https://hermes-agent.nousresearch.com/docs/guides/python-library)  
33. API Server | Hermes Agent \- nous research, 5월 28, 2026에 액세스, [https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server](https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server)  
34. Hermes Agent \- Open WebUI, 5월 28, 2026에 액세스, [https://docs.openwebui.com/getting-started/quick-start/connect-an-agent/hermes-agent/](https://docs.openwebui.com/getting-started/quick-start/connect-an-agent/hermes-agent/)  
35. Hermes Agent \- Raycast Store, 5월 28, 2026에 액세스, [https://www.raycast.com/dailin4321/hermes-agent](https://www.raycast.com/dailin4321/hermes-agent)  
36. Open WebUI | Hermes Agent, 5월 28, 2026에 액세스, [https://hermes-agent.nousresearch.com/docs/user-guide/messaging/open-webui](https://hermes-agent.nousresearch.com/docs/user-guide/messaging/open-webui)  
37. NemoClaw Quickstart with Hermes \- NVIDIA Documentation Hub, 5월 28, 2026에 액세스, [https://docs.nvidia.com/nemoclaw/get-started/quickstart-hermes](https://docs.nvidia.com/nemoclaw/get-started/quickstart-hermes)  
38. CODEX / OPEN AI / HELP MEGATHREAD : r/hermesagent \- Reddit, 5월 28, 2026에 액세스, [https://www.reddit.com/r/hermesagent/comments/1toq3lu/codex\_open\_ai\_help\_megathread/](https://www.reddit.com/r/hermesagent/comments/1toq3lu/codex_open_ai_help_megathread/)  
39. GitHub \- hkjarral/AVA-AI-Voice-Agent-for-Asterisk, 5월 28, 2026에 액세스, [https://github.com/hkjarral/AVA-AI-Voice-Agent-for-Asterisk](https://github.com/hkjarral/AVA-AI-Voice-Agent-for-Asterisk)  
40. AVA \- AI Voice Agent for Asterisk \- Quick Demo \- YouTube, 5월 28, 2026에 액세스, [https://www.youtube.com/watch?v=uapWzdHvF9A](https://www.youtube.com/watch?v=uapWzdHvF9A)  
41. AVA-AI-Voice-Agent-for-Asterisk/docs/contributing/architecture-quickstart.md at main, 5월 28, 2026에 액세스, [https://github.com/hkjarral/Asterisk-AI-Voice-Agent/blob/main/docs/contributing/architecture-quickstart.md](https://github.com/hkjarral/Asterisk-AI-Voice-Agent/blob/main/docs/contributing/architecture-quickstart.md)  
42. AVA-AI-Voice-Agent-for-Asterisk/docs/INSTALLATION.md at main \- GitHub, 5월 28, 2026에 액세스, [https://github.com/hkjarral/AVA-AI-Voice-Agent-for-Asterisk/blob/main/docs/INSTALLATION.md](https://github.com/hkjarral/AVA-AI-Voice-Agent-for-Asterisk/blob/main/docs/INSTALLATION.md)  
43. Fully self-hosted AI voice agent for Asterisk — launched on Product Hunt today \- Reddit, 5월 28, 2026에 액세스, [https://www.reddit.com/r/Asterisk/comments/1shfb7i/fully\_selfhosted\_ai\_voice\_agent\_for\_asterisk/](https://www.reddit.com/r/Asterisk/comments/1shfb7i/fully_selfhosted_ai_voice_agent_for_asterisk/)  
44. Building Your Own AI Call Center in 15 Minutes | Asterisk AI Voice Agent | by Haider Jarral, 5월 28, 2026에 액세스, [https://medium.com/@haider\_91468/building-your-own-ai-call-center-in-15-minutes-asterisk-ai-voice-agent-367cc8ce7b8f](https://medium.com/@haider_91468/building-your-own-ai-call-center-in-15-minutes-asterisk-ai-voice-agent-367cc8ce7b8f)  
45. Build a real-time AI voicebot with Asterisk \+ AudioSocket \+ STT/LLM/TTS or STS, 5월 28, 2026에 액세스, [https://community.asterisk.org/t/build-a-real-time-ai-voicebot-with-asterisk-audiosocket-stt-llm-tts-or-sts/109373](https://community.asterisk.org/t/build-a-real-time-ai-voicebot-with-asterisk-audiosocket-stt-llm-tts-or-sts/109373)  
46. Code Execution (Programmatic Tool Calling) \- Hermes Agent, 5월 28, 2026에 액세스, [https://hermes-agent.nousresearch.com/docs/user-guide/features/code-execution](https://hermes-agent.nousresearch.com/docs/user-guide/features/code-execution)  
47. pc-m/transcript-demo: Astricon 2019 presentation on Asterisk media streaming \- GitHub, 5월 28, 2026에 액세스, [https://github.com/pc-m/transcript-demo](https://github.com/pc-m/transcript-demo)  
48. Voice & TTS | Hermes Agent \- nous research, 5월 28, 2026에 액세스, [https://hermes-agent.nousresearch.com/docs/user-guide/features/tts](https://hermes-agent.nousresearch.com/docs/user-guide/features/tts)  
49. Hermes Agent — Configure Voice Control from Your Phone | by Rost Glukhov \- Medium, 5월 28, 2026에 액세스, [https://medium.com/@rosgluk/https-www-glukhov-org-ai-systems-hermes-hermes-voice-control-87d6a71d2ed8](https://medium.com/@rosgluk/https-www-glukhov-org-ai-systems-hermes-hermes-voice-control-87d6a71d2ed8)  
50. Anyone have a seamless two-way voice setup for their agent? : r/hermesagent \- Reddit, 5월 28, 2026에 액세스, [https://www.reddit.com/r/hermesagent/comments/1t7ddku/anyone\_have\_a\_seamless\_twoway\_voice\_setup\_for/](https://www.reddit.com/r/hermesagent/comments/1t7ddku/anyone_have_a_seamless_twoway_voice_setup_for/)  
51. \[Feature Request\]: Hold-to-Record Voice Mode (Alternative to Push-to-Toggle) · Issue \#26949 · NousResearch/hermes-agent \- GitHub, 5월 28, 2026에 액세스, [https://github.com/NousResearch/hermes-agent/issues/26949](https://github.com/NousResearch/hermes-agent/issues/26949)  
52. How to Run Local AI Models with Hermes Agent | Unsloth Documentation, 5월 28, 2026에 액세스, [https://unsloth.ai/docs/integrations/hermes-agent](https://unsloth.ai/docs/integrations/hermes-agent)  
53. All | Search powered by Algolia, 5월 28, 2026에 액세스, [https://hn.algolia.com/?query=OpenAI%20Audio%20Models\&type=story\&dateRange=all\&sort=byDate\&storyText=false\&prefix\&page=0](https://hn.algolia.com/?query=OpenAI+Audio+Models&type=story&dateRange=all&sort=byDate&storyText=false&prefix&page=0)

[image1]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAcAAAAcCAYAAACtQ6WLAAAAe0lEQVR4XmNgGOTAEYht0QVh4D8Qr0UXhAGQZAG6IAjoM0AkmZAFbYDYC4h3QyV9oXwwKALiEqjEWygfhFEASDIXXRAEdBkgkozoEiCwhgEiiRW8ZsAjCZLYhMTfhsQGS1pA2RlIbDAASYK8UwfEK5AlYADkeQl0wREPAGL/GMEfWDMiAAAAAElFTkSuQmCC>

[image2]: <data:image/png;base64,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>

[image3]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADgAAAAaCAYAAADi4p8jAAAB20lEQVR4Xu2XyysGURiHX1EilEtuJTtlw8rSwoatpZWFjZWFspGt2EhEoUTYyIaliIRCKQslovwByv1+/72dc3zvnOb0jfq++oZ56mnO/N4x5p05ZwyiiIiIVGII3sAv7RO8tLKFn6NDjGnGppJUvmIXwgY3sWOHGlfzoaGFVANNdgFk0R9o8IjcDSySqjXbhTDhekINpPJhuxA2TIPX8Ao+6/1DWCiOCyVm/bXZhRQhG27DT7sQlBPyn56pBC+RUTsMimv9pRL89IrsMCjc3JkdOpiDS/BVZGukZkEnnIIzolYKH+E0nA+Q58AHUufYFTlf4zichBcij0sPqR9utws+VMNZPTbrYUxv+RxpenwLM2ANfNMZ86K3rryYYjOpVozzxZjhcZ7Y92UE3pF6Y/J3J9+1eIu4itTJP8g7XcrJe8F8DDfBW34L78FjmCnqfvk7bNVjySDFbiSTtOXEb7NcOEDeXzIB+8W+qbku5Lc539ASPS4j781MGI3kfcI8DQ3miTF9sFuP+fh0PWbMx7ortxtc1luZr8IO2CuyhMEfAetw08r5AviFcAq7RM7fsNzMPtwImN+Takz+53IuxvXwANaJLKlUkFo7fxJ+pW+R+rNRYNUiIiL+Md+GcofraZJ7bgAAAABJRU5ErkJggg==>

[image4]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABMAAAAaCAYAAABVX2cEAAAA3klEQVR4XmNgGAWUgnlA/BmI/0PxAhRZCPjLgJAHYWdUaUyArBgb2AfEKuiC2AAjEG8H4vUMEMOCUKXBAJclGCAfiE2gbFyu+4MugAu8RWJ/YIAYxockpgbEnUh8vADZJaBwAfFvIoktA2IeJD5OAAqvzWhi6F7F5m2sADm8kMVABnRD+b+Q5PCCd+gCUABznTYQt6DJ4QS4vLCbASJ3D4g50eSwAhYg3osuCAVMDJhhhxMwA/EbID6JLoEEvgHxD3RBdLAKiD8yQNIXKF2B8h42oA/E2eiCo2AUDGkAAM4NNN65dbHtAAAAAElFTkSuQmCC>

[image5]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACMAAAAaCAYAAAA9rOU8AAABr0lEQVR4Xu2VvytGYRTHj6IIZZNMsqD8XoSVwaBk8QdQFAslSUoZDFJGk2TAoN5BBmXya0FSVv+ARcoi4pye5957fHvOe9W9tvdT3zrP9/s85973vad7iUr8H+NoGLSgkTcHrEE0DW5Z7WjmxQjrDM0UvlnVaOaBNLZ4ZH2hyQyz3tHMyjLrAU2F3GgBTY9kjWhmQRr2oekpI5d3YeCR2blEM8Q2a0qtN1grah0RekSt5OZoi1w+6tfIBIXPx9STe87CHOuDkgN3rE1fC3KBULMZ1gLrk1w+7xUidD5GhzV+3UnuUUgtvyZizXsWkh2jCRQ7Tz2qXqTfmytVLeyR3Syalw4MANmDfYO8kX0xYZfsfJbsTCN7atEMIRv30VQskX3BF7IzjbmnjlzYTMm8tKn8SdXCGNnNxD9R61dVa6zztEMurGLd+7rJZzLEh77WWM3En/T1M4XnQj6s1vl46ERD5P6haL2q9mkk60WTkneIqAGyiGvWDZpZOGVdoflH5EYr0MyK+VcXYYDcCzV31llHaKYgX/JyNPPigtJfcBHnrG4082YaDYN+NEqUyMoPthZgLP5dWF0AAAAASUVORK5CYII=>

[image6]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAsAAAAbCAYAAACqenW9AAAAWUlEQVR4XmNgGAWDFnAA8Vcg/o8D+8AUMkIFFgFxBRDvRGKXAXE+TCEIgExkQuL/QGITBCBbiAIsDCQo7gfiD+iCuADIVJAGogBIsQ66IDYgz0CCe0fBIAEANQ0VXRjhPe4AAAAASUVORK5CYII=>

[image7]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAKYAAAAaCAYAAAA9gCd5AAAFJ0lEQVR4Xu2aScwtQxTHj5ngmWIe3icsPDHPBC+G4BEWRN57q48gLAhBBInYWRjeQrCwsBDDwhgSQywkiIhEIkEibB4RJOZ5HuqXqqPrnVtVt++9rfv2l/4lJ9/t/6nurq5TXVV96hMZGBgYGGiHM6yQYaUVlgCHWmFKNne2oxXnnN2dbWzFiE7jfYWzG62Y4W5ni1bsMUc4e96KU/KnFXrCP1aI6Czeezv71Ipj+MbZCiu2zPvOfhTfqNjfUj0Hdfsy8mFfONsl+JXNpLnO9JeUR555hpGe9svRSbwJ2pZWDJwv6bdpB0nrXaCdMsWvUq4nnelIK07BA86esWIEdTjbinPG687usmKg9Xif4Ow3K0YwyuQqRGe4wIotw9qQ+q2zjoCOlim2lrxvUkrXOVi8f95H002k/BytxvsPKa8tqejTVgzcKeVO3QaPia/j9tYhfprG96p1BN519oIVp+BCKQf0KSn75wnqeboVA43E+35nl1nRcaw5piJbGW0L8dMOhv+G8JtAx/A113WDl0bEW8T7TrWOQCkIcLizR5ztE46ZXR6V0ZfgY2evGQ3OkqoNWVKc4+ykDUq0w8nOznS2Snx9+EsGZv+4UIB1+5tWDMwc79+lGpZPifRLg6Zsa46Vw5xd6+wl8X5+YylS57eJdszzpGp0tZ+DL0fJ94H4KRgo96Cza5wthOMYjlODAG3GS42fDs5x6UVoGl4obZ+UfV8V/Y+bZfT5Ykq+IizC6ZTAReIFt36lKnTa0o1K60sF/75WbIkDxd//OWfXRXa9VB0iV//SeupqZ5dHx/F1Utfk+DSjKbq+3Mg6WoA14abhN38ZDcexRkafL2bqeDN9wR0yegOOWe8oFwctB74nrWigDFNWCYJzVE3bJpxTB11fLrMOqdaXr1hHgMbNPTsdO4ZyDxktphSsJyR/H8uCjLZHzvbwp2TZ1RzfI6PPlYKlXqm+deJdhAt8Hh3rCMG6SVkMWgrecHzjdkQoc64VDaxnmGrr2M7hnDpw71z9dUrKjWTLJX9uDCMN5fazjgj8C1YM4PvKihlIW9n2yNmkOUXqsZMVExwt5XapE+8iXIAcpKJTW8xxCU25UvK+GMocYsWW4N7kIVP8JOPrP84PN8n4cvjjtXwMPtamXTPuGZTVUi47U7wZxu3Fv0topaSpXV9yfgrK6DqmTZjOuPc66wjgyz2bkvO/J5WP9IgtZ1NM+C8xGhwk3qf5S7IDbX78KFfJ6DPkIHVYKjtzvLmA9mxtoFQ+Ep3tKAv6J+E3HwNrI5/C1FB6iP+TN8Tf224xwnLxvresw0CZlVaU6lzSaPyOd5V+iH4rbIO+bEXx6aG4fdjW6wJy1Qw0dXjH2dtWDDQSb00NYWzC85evWAs6X7IWgkJA8C8an3Kb+CmzTT4Sn+b4OhgjuXacE8XvndMBWNd9Kz51tlvwW9Y7e9aKjnvFP/f6cEzqiGOe1eZ84SLJB+xD8b5csNuA+/O1XQfKkvNMMXO87Rfbi5JvONaeBHMaeBM119dHjpF8u0xKU9fpEv3gzTFTvHXdeF841puVPvHxT7puaHKfuUsYbQ+w4hSQhmNXqM+wocLsmmLmeO/p7JfwezvxF0utD2PotEw5k/CZs72s2EP4lz+2C5tgpsB1DB9ouQwHNBLv4509Ln5NUJfbJb2tluJW2XBnpO+Ql3vYilPA/xjooNA3Sp2y83gvWiEDua6lRlNpnGXiZ6o+weYBL1WOpRjvgYGBgYGBgYGBnvMvFTFWYlmRdwwAAAAASUVORK5CYII=>

[image8]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABMAAAAaCAYAAABVX2cEAAAA0klEQVR4Xu2SPw5BQRDGP1EhcSCJAyChcwmlxAE4gBtoHUKh1ugdAfEnKCiEmcw8kXk7D6GR7C/5mvf78nZ3doHIt4woB8rtKUt1OcrKuC2lrt4lKYeYQlzZihC8Ay7PrVCyFkrRgZSbVijsLvajB8/IW7kKcX0rPJJjtCgNyIBrmpm6wqP9Ai4vKF2Tnjpv1ymSeXnX/dG81vBXrkDcwAqPrGNMIK5oRYg8pPyT9zWElNtWQG7vrZ+NKUfKjrKh7ClXdSXKSb+x484Z8mwikf/nDp2xQiLohmf0AAAAAElFTkSuQmCC>

[image9]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAwAAAAbCAYAAABIpm7EAAAAnklEQVR4XmNgGAXDAvwH4hw0sYtAvAFNDAx4GSAa+NDEQWIFaGJg0MsAkUQGYlAxZjRxMPgLxchgOgOmIXAAkjiLJnYDKo4VgCQCsIgdQRMDgyAGiCQrmjhIzAvKXosscZkBIpmNJAbyD0iMiQESIJxIcmCJR1AahJ9AxXdA+augfDgACfqgC+ICII/iDAls4DQDiRquA3EZuuAoQAIAN2QnUeVvBUwAAAAASUVORK5CYII=>