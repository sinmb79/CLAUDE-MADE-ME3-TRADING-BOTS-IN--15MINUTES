# 3-Bot 암호화폐 자동매매 시스템

> **MACD 모멘텀 · RSI+VWAP 반전 · CVD 다이버전스**
> Binance 거래소 연동 · 테스트넷 기본 설정 · Python 3.11+

---

## 이 프로그램이 뭔가요?

세 가지 전략을 사용하는 **독립적인 자동매매 봇 3개**를 동시에 실행합니다.
BTC, ETH, SOL의 5분봉을 기준으로 Binance에서 자동으로 매매합니다.

| 봇 | 전략 | 잘 맞는 시장 상황 |
|----|------|-----------------|
| **MACD** | EMA 크로스오버 모멘텀 (3/15/3) | 추세 장 |
| **RSI + VWAP** | 극단값에서 역추세 진입 | 횡보 / 과매수·과매도 구간 |
| **CVD** | 거래량-가격 다이버전스 | 숨겨진 매집/분산 구간 |

세 봇은 **공통 리스크 매니저** 하나를 공유하며 포지션 한도와 일일 손실 한도를 함께 관리합니다.

---

## 주요 기능

- 실거래 전 2024년 과거 데이터로 백테스트 가능
- 터미널 실시간 대시보드 (Rich UI)
- 다층 리스크 관리 (포지션 수 제한, 일일 낙폭 자동 정지, 트레이드 사이즈 상한)
- **기본값이 테스트넷** — 설정을 바꾸지 않으면 실제 돈은 절대 건드리지 않음
- `config.py` 하나로 모든 파라미터 조정 가능

---

## 필요한 것

- Python **3.11** 이상
- [Binance 계정](https://www.binance.com) (테스트넷은 무료, 실제 돈 불필요)
- Windows / macOS / Linux

---

## 빠른 시작 (약 5분)

### 1단계 — 코드 다운로드 및 의존성 설치

```bash
git clone https://github.com/sinmb79/CLAUDE-MADE-ME3-TRADING-BOTS-IN--15MINUTES.git
cd CLAUDE-MADE-ME3-TRADING-BOTS-IN--15MINUTES

pip install -r requirements.txt
```

> 가상환경 사용을 권장합니다:
> ```bash
> python -m venv venv
> source venv/bin/activate      # macOS / Linux
> venv\Scripts\activate         # Windows
> pip install -r requirements.txt
> ```

---

### 2단계 — Binance 테스트넷 API 키 발급 (무료)

1. **[https://testnet.binance.vision/](https://testnet.binance.vision/)** 접속
2. GitHub 계정으로 로그인
3. **"Generate HMAC_SHA256 Key"** 클릭
4. **API Key**와 **Secret Key**를 복사

> 테스트넷은 가상 자금을 사용합니다. 실제 손실 없음.

---

### 3단계 — API 키 설정

```bash
cp .env.example .env
```

`.env` 파일을 열어 아래와 같이 입력합니다:

```
BINANCE_API_KEY=발급받은_API_키_입력
BINANCE_API_SECRET=발급받은_시크릿_키_입력
TESTNET=true
```

> **중요:** 충분히 검증하기 전까지 `TESTNET=true`를 유지하세요.

---

### 4단계 — 백테스트 먼저 실행 (필수 권장)

실거래 전 반드시 과거 데이터로 전략을 검증하세요:

```bash
python main.py backtest
```

아래와 같은 결과가 출력됩니다:

```
Fetching historical data 2024-01-01 → 2024-12-31 …
  BTCUSDT: 105120 bars
  ETHUSDT: 105120 bars
  SOLUSDT: 105120 bars

[MACD]  BTCUSDT | 거래: 142회 | 승률: 51.4% | PnL: $+34.21 | 최대낙폭: 4.1% | Sharpe: 1.23 | PF: 1.41
[RSI]   BTCUSDT | 거래:  87회 | 승률: 54.0% | PnL: $+19.84 | 최대낙폭: 3.2% | Sharpe: 0.98 | PF: 1.28
[CVD]   BTCUSDT | 거래:  63회 | 승률: 49.2% | PnL: $+11.07 | 최대낙폭: 5.7% | Sharpe: 0.87 | PF: 1.19
...
```

> Binance API 속도 제한으로 인해 2~5분 정도 소요됩니다.

---

### 5단계 — 테스트넷에서 실거래 실행

```bash
# 옵션 A: 거래만 실행 (로그는 logs/live_trader.log에 저장)
python main.py live

# 옵션 B: 거래 + 실시간 터미널 대시보드
python main.py dashboard
```

종료는 `Ctrl+C`.

---

## 대시보드 화면

`python main.py dashboard` 실행 시 아래와 같은 실시간 화면이 표시됩니다:

```
┌──────────────────── MACD 봇 ───────────────────┐
│ [11:32:01] BUY 신호 BTCUSDT $50 @ 68234.10    │
│ [11:31:31] 신호 없음 — 대기 중                 │
│ ...                                            │
│ 수익: +$12.40 | 거래: 8회 | 승률: 62.5%       │
└────────────────────────────────────────────────┘
┌────────────────── 최근 체결 내역 ──────────────┐
│ 봇    방향   크기    체결가      수익           │
│ MACD  BUY   $50    68234.10    —              │
│ RSI   SELL  $50    3521.44     +$2.10         │
└────────────────────────────────────────────────┘
```

2초마다 자동 갱신됩니다.

---

## 프로젝트 구조

```
├── main.py                  진입점 — CLI 명령 분기
├── config.py                모든 파라미터 설정 (여기서 조정)
├── backtest.py              이벤트 기반 과거 데이터 백테스터
├── live_trader.py           비동기 실시간 매매 루프
├── risk_manager.py          전역 리스크 관리 게이트
├── dashboard.py             Rich 터미널 대시보드
├── .env.example             API 키 템플릿 (이 파일을 .env로 복사)
├── requirements.txt         Python 의존성 목록
│
├── exchange/
│   └── binance_client.py    Binance REST API 래퍼
│
├── strategies/
│   ├── base_strategy.py     추상 기반 클래스 (Signal / Trade 데이터클래스)
│   ├── macd_strategy.py     MACD EMA 크로스오버 봇
│   ├── rsi_vwap_strategy.py RSI 과매수/과매도 + VWAP 필터 봇
│   └── cvd_strategy.py      누적 거래량 델타 다이버전스 봇
│
└── logs/
    └── live_trader.log      실행 로그 (자동 생성, git 미포함)
```

---

## 설정 가이드

모든 조정은 `config.py` 하나에서만 합니다. 전략 파일을 직접 수정할 필요가 없습니다.

### 거래 종목 및 타임프레임

```python
SYMBOLS   = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TIMEFRAME = "5m"
```

### 리스크 설정

```python
RISK = {
    "max_risk_per_trade_pct": 1.0,    # 트레이드당 계좌의 최대 1%
    "max_open_positions":     3,       # 전체 봇 합산 최대 3개 동시 포지션
    "max_daily_drawdown_pct": 5.0,    # 일일 손실 5% 초과 시 전체 봇 자동 정지
    "default_stop_loss_pct":  2.0,    # 손절 = 진입가 ± 2%
    "default_take_profit_pct": 4.0,   # 익절 = 진입가 ± 4%  (리스크 대비 보상 2:1)
}
```

### 전략별 파라미터

```python
MACD_PARAMS = {
    "fast": 3, "slow": 15, "signal": 3,  # EMA 기간
    "min_size_usd": 5,                    # 약한 신호일 때 거래 금액
    "max_size_usd": 50,                   # 강한 신호일 때 거래 금액
}

RSI_VWAP_PARAMS = {
    "rsi_period": 14,
    "rsi_oversold": 30, "rsi_overbought": 70,
    "vwap_period": 20,
    "max_size_usd": 50,
}

CVD_PARAMS = {
    "lookback": 20,          # 다이버전스 탐지 기준 봉 수
    "divergence_pct": 0.5,   # 최소 다이버전스 임계값 (%)
    "max_size_usd": 50,
}
```

### 백테스트 기간

```python
BACKTEST = {
    "start": "2024-01-01",
    "end":   "2024-12-31",
    "initial_capital": 1000.0,   # 초기 자본금 (달러)
    "fee_pct": 0.075,             # Binance 표준 수수료
    "slippage_pct": 0.05,         # 슬리피지 가정치
}
```

---

## 전략 상세 설명

### 봇 1: MACD 모멘텀 (3/15/3)

EMA 크로스오버를 이용해 모멘텀 전환을 포착합니다.

- **매수 신호:** MACD 선이 시그널 선을 **위로** 돌파
- **매도 신호:** MACD 선이 시그널 선을 **아래로** 돌파
- **사이즈 강화:** 크로스가 영(0)선 아래/위에서 발생하면 더 강한 신호로 판단 → 최대 사이즈 사용
- **적합한 상황:** 방향성이 명확한 추세 장

### 봇 2: RSI + VWAP 반전

과열·과매도 구간을 역추세로 공략합니다.

- **매수 신호:** RSI < 30 (과매도) AND 가격 < VWAP AND RSI가 반등 시작
- **매도 신호:** RSI > 70 (과매수) AND 가격 > VWAP AND RSI가 하락 시작
- **필터 조건:** RSI가 이미 방향을 틀기 시작했을 때만 진입 (칼날 잡기 방지)
- **적합한 상황:** 횡보 / 박스권 장

### 봇 3: CVD 다이버전스

매수 거래량과 매도 거래량의 누적 차이(CVD)를 추적합니다.

- **매수 신호:** 가격이 최근 저점 부근인데 CVD는 새 저점을 만들지 않음 → 매수세가 가격을 방어 중
- **매도 신호:** 가격이 최근 고점 부근인데 CVD는 새 고점을 만들지 않음 → 매도세가 흡수 중
- **적합한 상황:** 브레이크아웃 직전, 숨겨진 매집/분산 구간

---

## 리스크 매니저 동작 원리

모든 주문은 실행 전 `RiskManager.approve()`를 반드시 통과해야 합니다:

```
1. 시스템이 정지(halt) 상태인가?          → 거부
2. 최대 동시 포지션(3개)에 도달했는가?    → 거부
3. 일일 낙폭이 5%를 초과했는가?           → 전체 정지 후 거부
4. 거래 사이즈가 계좌의 1%를 초과하는가?  → 거부
5. 모든 조건 통과                          → 승인
```

일일 정지는 **UTC 00:00 자정에 자동 해제**됩니다.

---

## 실거래 전환 방법 (실제 돈 사용 시)

> 테스트넷에서 충분히 검증한 후에만 진행하세요.

1. [binance.com](https://www.binance.com)에서 실거래 API 키 발급
   - **Spot Trading 권한만** 부여 (출금 권한 절대 부여 금지)
2. `.env` 파일 수정:
   ```
   BINANCE_API_KEY=실거래_API_키
   BINANCE_API_SECRET=실거래_시크릿_키
   TESTNET=false
   ```
3. `config.py`에서 `max_size_usd` 값을 작게 줄여 초기 테스트
4. `logs/live_trader.log`를 주의 깊게 모니터링

---

## 자주 묻는 질문

**Q: Binance 유료 구독이 필요한가요?**
A: 아닙니다. 무료 계정으로 충분합니다. 테스트넷은 GitHub 로그인만 있으면 됩니다.

**Q: 종목을 추가할 수 있나요? (예: BNBUSDT)**
A: 네. `config.py`의 `SYMBOLS` 리스트에 심볼 문자열을 추가하면 됩니다.

**Q: 나만의 전략을 추가할 수 있나요?**
A: 네. `strategies/base_strategy.py`의 `BaseStrategy`를 상속하고 `generate_signal(df)` 메서드를 구현한 뒤, `live_trader.py`의 `LiveTrader`에 봇을 추가하면 됩니다.

**Q: 백테스트가 왜 오래 걸리나요?**
A: Binance API 속도 제한 때문입니다. 3개 종목의 1년치 5분봉 데이터를 가져오려면 많은 API 호출이 필요합니다.

**Q: 봇이 아무 거래도 안 해요.**
A: 흔한 원인 두 가지: (1) `config.py`의 `max_size_usd`가 계좌 잔고의 1%를 초과함 → 사이즈를 줄이거나 테스트넷 잔고를 늘리세요; (2) 현재 시장 상황이 전략 신호 조건에 맞지 않음.

---

## 주의사항 및 면책 조항

> **이 소프트웨어는 교육 목적으로 제공됩니다.**
>
> - 암호화폐 거래는 상당한 재정적 위험을 수반합니다.
> - 과거 백테스트 성과는 미래 수익을 보장하지 않습니다.
> - 반드시 테스트넷에서 먼저 검증하세요.
> - 잃어도 괜찮은 금액만 투자하세요.
> - 이 프로그램 사용으로 인한 재정적 손실에 대해 개발자는 책임을 지지 않습니다.

---

## 라이선스

MIT License — 자유롭게 사용, 수정, 배포 가능합니다.
