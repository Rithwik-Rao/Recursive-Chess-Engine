import chess
import chess.engine
import chess.pgn

from main import iterative_deepening, reset_search_state


# ==========================================
# CONFIGURATION
# ==========================================

STOCKFISH_PATH = r"C:\vs code\Python\Chess_Bot\stockfish\stockfish-windows-x86-64-universal.exe"

OUR_DEPTH = 3
STOCKFISH_DEPTH = 3

TOTAL_GAMES = 2


# ==========================================
# BENCHMARK
# ==========================================

def play_match():

    stockfish = chess.engine.SimpleEngine.popen_uci(
        STOCKFISH_PATH
    )

    results = {
        "wins": 0,
        "losses": 0,
        "draws": 0
    }

    try:

        for game_number in range(TOTAL_GAMES):

            print("\n")
            print("=" * 50)

            print(f"GAME {game_number + 1}")

            print("=" * 50)

            reset_search_state()

            board = chess.Board()

            game = chess.pgn.Game()

            node = game

            # Alternate our bot's color
            our_color = (
                chess.WHITE
                if game_number % 2 == 0
                else chess.BLACK
            )

            game.headers["Event"] = "Our Bot vs Stockfish"

            game.headers["White"] = (
                "Our Bot"
                if our_color == chess.WHITE
                else "Stockfish"
            )

            game.headers["Black"] = (
                "Stockfish"
                if our_color == chess.WHITE
                else "Our Bot"
            )

            while not board.is_game_over(claim_draw=True):

                print(board)
                print()

                if board.turn == our_color:

                    print("Our Bot is thinking...")

                    move = iterative_deepening(
                        board,
                        OUR_DEPTH
                    )

                else:

                    print("Stockfish is thinking...")

                    result = stockfish.play(
                        board,
                        chess.engine.Limit(
                            depth=STOCKFISH_DEPTH
                        )
                    )

                    move = result.move

                if move is None:
                    break

                print("Move:", move)

                board.push(move)

                node = node.add_variation(move)

                print("-" * 40)

            # Game finished

            game_result = board.result(claim_draw=True)

            game.headers["Result"] = game_result

            print("\nGame finished!")
            print("Result:", game_result)

            # Track results from our bot's perspective

            if game_result == "1/2-1/2":

                results["draws"] += 1

            elif (
                game_result == "1-0"
                and our_color == chess.WHITE
            ) or (
                game_result == "0-1"
                and our_color == chess.BLACK
            ):

                results["wins"] += 1

            else:

                results["losses"] += 1

            filename = f"benchmark_{game_number + 1}.pgn"

            with open(filename, "w") as pgn_file:

                exporter = chess.pgn.FileExporter(pgn_file)

                game.accept(exporter)

            print("PGN saved:", filename)

    finally:

        stockfish.quit()

    print("\n")
    print("=" * 50)

    print("FINAL BENCHMARK RESULTS")

    print("=" * 50)

    print("Wins:", results["wins"])
    print("Losses:", results["losses"])
    print("Draws:", results["draws"])

    total = sum(results.values())

    score = (
        results["wins"] + results["draws"] * 0.5
    )

    print(f"Score: {score}/{total}")

    if total:
        print(
            "Score percentage:",
            round(score / total * 100, 2),
            "%"
        )


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    play_match()