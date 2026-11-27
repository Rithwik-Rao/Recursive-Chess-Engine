import chess
import chess.pgn
import random
import time

# ==========================================
# 1. PIECE VALUES
# ==========================================

piece_values = {
    chess.PAWN: 100,
    chess.KNIGHT: 300,
    chess.BISHOP: 300,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0
}


# ==========================================
# 2. POSITION EVALUATION
# ==========================================

def evaluation_score(board):

    score = 0

    for square, piece in board.piece_map().items():

        value = piece_values[piece.piece_type]

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    return score


# ==========================================
# 3. MOVE ORDERING
# ==========================================

def move_priority(board, move):

    score = 0

    if board.is_capture(move):

        attacker = board.piece_at(move.from_square)

        if board.is_en_passant(move):
            victim_value = piece_values[chess.PAWN]
        else:
            victim = board.piece_at(move.to_square)
            victim_value = piece_values[victim.piece_type]

        attacker_value = piece_values[attacker.piece_type]

        # MVV-LVA
        score += 10 * victim_value - attacker_value

    # Pawn promotion
    if move.promotion:
        score += 1000 + piece_values[move.promotion]

    # Check
    board.push(move)

    if board.is_check():
        score += 500

    board.pop()

    return score


def ordered_moves(board):

    moves = list(board.legal_moves)

    moves.sort(
        key=lambda move: move_priority(board, move),
        reverse=True
    )

    return moves


# ==========================================
# 4. MINIMAX + ALPHA BETA
# ==========================================

def minimax(board, depth, alpha, beta):

    if board.is_checkmate():
        return -100000 if board.turn == chess.WHITE else 100000

    if board.is_game_over():
        return 0

    if depth == 0:
        return evaluation_score(board)

    if board.turn == chess.WHITE:

        best_score = float("-inf")

        for move in ordered_moves(board):

            board.push(move)

            score = minimax(
                board,
                depth - 1,
                alpha,
                beta
            )

            board.pop()

            best_score = max(best_score, score)

            alpha = max(alpha, best_score)

            if alpha >= beta:
                break

        return best_score

    else:

        best_score = float("inf")

        for move in ordered_moves(board):

            board.push(move)

            score = minimax(
                board,
                depth - 1,
                alpha,
                beta
            )

            board.pop()

            best_score = min(best_score, score)

            beta = min(beta, best_score)

            if alpha >= beta:
                break

        return best_score


# ==========================================
# 5. BEST MOVE
# ==========================================

def best_move(board, depth):

    best_moves = []

    best_score = float("-inf") if board.turn == chess.WHITE else float("inf")

    alpha = float("-inf")
    beta = float("inf")

    for move in ordered_moves(board):

        board.push(move)

        score = minimax(
            board,
            depth - 1,
            alpha,
            beta
        )

        board.pop()

        if board.turn == chess.WHITE:

            if score > best_score:
                best_score = score
                best_moves = [move]

            elif score == best_score:
                best_moves.append(move)

            alpha = max(alpha, best_score)

        else:

            if score < best_score:
                best_score = score
                best_moves = [move]

            elif score == best_score:
                best_moves.append(move)

            beta = min(beta, best_score)

    return random.choice(best_moves)


# ==========================================
# 6. ITERATIVE DEEPENING
# ==========================================

def iterative_deepening(board, max_depth):

    best = None

    for depth in range(1, max_depth + 1):

        start = time.time()

        best = best_move(board, depth)

        elapsed = time.time() - start

        print(f"Depth: {depth}")
        print(f"Best move: {best}")
        print(f"Time taken: {elapsed:.3f} seconds")
        print("-" * 30)

    return best


# ==========================================
# 7. GAME SIMULATION + PGN
# ==========================================

board = chess.Board()

game = chess.pgn.Game()

node = game

game.headers["Event"] = "Our Chess Engine"
game.headers["White"] = "Iterative Deepening Bot"
game.headers["Black"] = "Iterative Deepening Bot"

game_number = 1

while not board.is_game_over():

    print(board)
    print()

    move = iterative_deepening(board, 6)

    print("Selected move:", move)

    board.push(move)

    node = node.add_variation(move)

    print("\n" + "=" * 40 + "\n")


# ==========================================
# 8. SAVE GAME
# ==========================================

print(board)

print("\nGame finished!")
print("Result:", board.result())

game.headers["Result"] = board.result()

filename = f"game_{game_number}.pgn"

with open(filename, "w") as pgn_file:

    exporter = chess.pgn.FileExporter(pgn_file)

    game.accept(exporter)

print(f"Game saved to {filename}")