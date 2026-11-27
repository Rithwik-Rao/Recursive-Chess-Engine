# Recursive Chess Engine

A custom chess engine built in Python using `python-chess`, implementing recursive adversarial search algorithms from scratch. Designed to play, evaluate positions, and benchmark matches against Stockfish with full PGN game logging.

## Features

- **Minimax with Alpha-Beta Pruning:** Recursively searches the game tree while pruning suboptimal branches to reach deeper plies efficiently.
- **Iterative Deepening:** Incrementally increases search depth to improve search control and support stronger move ordering.
- **Move Ordering:** Evaluates high-priority candidate moves first (such as captures and tactical threats) to maximize Alpha-Beta cutoffs.
- **Quiescence Search:** Extends search through tactical capture sequences at leaf nodes to mitigate the horizon effect.
- **Board Evaluation:** Scores positions using material balance and heuristic positional evaluation.
- **Stockfish Benchmarking & PGN Export:** Runs automated matches against configurable Stockfish skill levels via UCI and exports completed games in standard `.pgn` format for post-game analysis.

## Tech Stack

- **Language:** Python 3.8+
- **Chess Library:** [`python-chess`](https://pypi.org/project/chess/) (move generation, board state, UCI engine communication, and PGN export)
- **Benchmark Opponent:** [Stockfish](https://stockfishchess.org/) (external local binary)

## Installation

1. **Clone the repository**
   ```bash
   git clone [https://github.com/Rithwik-Rao/Recursive-Chess-Engine.git](https://github.com/Rithwik-Rao/Recursive-Chess-Engine.git)
   cd Recursive-Chess-Engine
   ```

2. **Install dependencies**
   ```bash
   pip install chess
   ```

## Stockfish Setup (Required for Benchmarking)

Stockfish executables are intentionally excluded from this repository via `.gitignore` to keep the codebase lightweight and avoid committing large platform-specific binaries to GitHub.

To run matches or benchmarks against Stockfish locally:

1. Download the latest Stockfish release (e.g., **Stockfish 19**) for your operating system from the [official Stockfish download page](https://stockfishchess.org/download/).
2. Extract the downloaded archive and place the folder/executable inside a `stockfish/` directory in the root of this project (this directory is already ignored by `.gitignore`).
3. Update the Stockfish executable path in the Python script to match your local file path:
   ```python
   # Example (Windows)
   STOCKFISH_PATH = "stockfish/stockfish-windows-x86-64-avx2.exe"

   # Example (Linux / macOS)
   STOCKFISH_PATH = "./stockfish/stockfish"
   ```

## Usage

Run the engine from the project root:

```bash
python main.py
```

After a match finishes, the exported `.pgn` file can be imported into [Lichess Analysis](https://lichess.org/paste) or Chess.com to review the game move by move.

## Project Structure

```text
Recursive-Chess-Engine/
├── main.py              # Engine logic (Minimax, Alpha-Beta, Quiescence, evaluation)
├── stockfish/           # Local Stockfish binary (ignored via .gitignore)
├── .gitignore           # Excludes Stockfish binaries, __pycache__, and temp files
└── README.md
```

## Planned Enhancements

- Transposition tables using Zobrist hashing to cache repeated board states
- Opening book integration (Polyglot) for stronger early-game play
- Null-move pruning and killer-move heuristics for deeper tactical search
