# TempusOnePs
 ________                                                      ______                       _______
/        |                                                    /      \                     /       \
$$$$$$$$/______   _____  ____    ______   __    __   _______ /$$$$$$  | _______    ______  $$$$$$$  | _______
   $$ | /      \ /     \/    \  /      \ /  |  /  | /       |$$ |  $$ |/       \  /      \ $$ |__$$ |/       |
   $$ |/$$$$$$  |$$$$$$ $$$$  |/$$$$$$  |$$ |  $$ |/$$$$$$$/ $$ |  $$ |$$$$$$$  |/$$$$$$  |$$    $$//$$$$$$$/
   $$ |$$    $$ |$$ | $$ | $$ |$$ |  $$ |$$ |  $$ |$$      \ $$ |  $$ |$$ |  $$ |$$    $$ |$$$$$$$/ $$      \
   $$ |$$$$$$$$/ $$ | $$ | $$ |$$ |__$$ |$$ \__$$ | $$$$$$  |$$ \__$$ |$$ |  $$ |$$$$$$$$/ $$ |      $$$$$$  |
   $$ |$$       |$$ | $$ | $$ |$$    $$/ $$    $$/ /     $$/ $$    $$/ $$ |  $$ |$$       |$$ |     /     $$/
   $$/  $$$$$$$/ $$/  $$/  $$/ $$$$$$$/   $$$$$$/  $$$$$$$/   $$$$$$/  $$/   $$/  $$$$$$$/ $$/      $$$$$$$/
                               $$ |                                              Quant & Algo Trading Platform
                               $$ |
                               $$/
--------------------------------------------------------------------------------------------------------------
## System structures
📦 TempusOnePs/
│
├── config/
│   ├── config.json               # Pipeline definition & scheduling
│   └── config.sample.json
│
├── core/
│   ├── scheduler.py              # Job scheduler (cron/interval)
│   ├── service_loader.py         # Dynamic service loader
│   ├── utils.py                  # Utility functions
│   └── service/                  # Base classes for services
│       ├── base_service.py       # Base service class
│       ├── base_signal.py        # Base signal class
│       └── base_execution.py     # Base execution class
│
├── docs/                         # Documentation
│
├── lib/                          # External libraries & APIs
│   ├── stockHistory.py           # Market data (DNSE, SSI, VPS, VNDirect) & VN30F1M ticker
│   └── telegram_api.py           # Telegram integration (Broker SDK moved to vnbrokers dependency)
│
├── strategies/                   # Strategy implementations (Data, Signals, Execution, Log)
│   └── base/                     # Base/example strategy
│
├── tools/                        # Utility scripts
│
├── run.py                        # Main entry point (single run)
├── run-cron.py                   # Scheduler entry point
├── pyproject.toml                # Project configuration & dependencies
└── README.md