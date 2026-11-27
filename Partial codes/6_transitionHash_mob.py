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

transposition_table = {}

EXACT = 0
LOWERBOUND = 1
UPPERBOUND = 2

MATE_SCORE = 100000


# ==========================================
# 2. MATERIAL EVALUATION
# ==========================================

def material_score(board):

    score = 0

    for square, piece in board.piece_map().items():

        value = piece_values[piece.piece_type]

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    return score


# ==========================================
# 3. PIECE-SQUARE TABLES
# ==========================================

def center_bonus(square):

    file = chess.square_file(square)
    rank = chess.square_rank(square)

    distance = abs(file - 3.5) + abs(rank - 3.5)

    return int((7 - distance) * 10)


def positional_bonus(board, square, piece):

    if piece.color == chess.WHITE:
        oriented_square = square
    else:
        oriented_square = chess.square_mirror(square)

    rank = chess.square_rank(oriented_square)

    center = center_bonus(oriented_square)

    if piece.piece_type == chess.PAWN:
        return rank * 10 + center // 3

    elif piece.piece_type == chess.KNIGHT:
        return center

    elif piece.piece_type == chess.BISHOP:
        return center // 2

    elif piece.piece_type == chess.ROOK:
        return 20 if rank == 6 else 0

    elif piece.piece_type == chess.QUEEN:
        return center // 3

    elif piece.piece_type == chess.KING:
        return -center // 2

    return 0


# ==========================================
# 4. MOBILITY EVALUATION
# ==========================================

def mobility_score(board):

    white_mobility = 0
    black_mobility = 0

    for color in [chess.WHITE, chess.BLACK]:

        mobility = 0

        for piece_type in [
            chess.KNIGHT,
            chess.BISHOP,
            chess.ROOK,
            chess.QUEEN
        ]:

            for square in board.pieces(piece_type, color):

                mobility += len(board.attacks(square))

        if color == chess.WHITE:
            white_mobility = mobility
        else:
            black_mobility = mobility

    return (white_mobility - black_mobility) * 2


# ==========================================
# 5. DOUBLED PAWN PENALTY
# ==========================================

def doubled_pawn_penalty(board, color):

    penalty = 0

    for file in range(8):

        pawns = 0

        for rank in range(8):

            square = chess.square(file, rank)

            piece = board.piece_at(square)

            if (
                piece
                and piece.piece_type == chess.PAWN
                and piece.color == color
            ):
                pawns += 1

        if pawns > 1:
            penalty += (pawns - 1) * 20

    return penalty


# ==========================================
# 6. ISOLATED PAWN PENALTY
# ==========================================

def isolated_pawn_penalty(board, color):

    penalty = 0

    pawns = board.pieces(chess.PAWN, color)

    occupied_files = {
        chess.square_file(square)
        for square in pawns
    }

    for square in pawns:

        file = chess.square_file(square)

        left = file - 1 in occupied_files
        right = file + 1 in occupied_files

        if not left and not right:
            penalty += 15

    return penalty


# ==========================================
# 7. PASSED PAWN BONUS
# ==========================================

def passed_pawn_bonus(board, color):

    bonus = 0

    enemy_color = not color

    enemy_pawns = board.pieces(chess.PAWN, enemy_color)

    for square in board.pieces(chess.PAWN, color):

        file = chess.square_file(square)
        rank = chess.square_rank(square)

        is_passed = True

        for enemy_square in enemy_pawns:

            enemy_file = chess.square_file(enemy_square)
            enemy_rank = chess.square_rank(enemy_square)

            # Check same and adjacent files
            if abs(enemy_file - file) > 1:
                continue

            # Check whether enemy pawn is ahead
            if color == chess.WHITE and enemy_rank > rank:
                is_passed = False
                break

            if color == chess.BLACK and enemy_rank < rank:
                is_passed = False
                break

        if is_passed:

            if color == chess.WHITE:
                advancement = rank
            else:
                advancement = 7 - rank

            bonus += advancement * 15

    return bonus


# ==========================================
# 8. KING SAFETY
# ==========================================

def king_safety(board, color):

    king_square = board.king(color)

    if king_square is None:
        return 0

    file = chess.square_file(king_square)
    rank = chess.square_rank(king_square)

    direction = 1 if color == chess.WHITE else -1

    shield = 0

    for f in range(
        max(0, file - 1),
        min(7, file + 1) + 1
    ):

        r = rank + direction

        if 0 <= r < 8:

            square = chess.square(f, r)

            piece = board.piece_at(square)

            if (
                piece
                and piece.piece_type == chess.PAWN
                and piece.color == color
            ):
                shield += 10

    return shield


# ==========================================
# 9. COMPLETE EVALUATION
# ==========================================

def evaluation_score(board):

    score = material_score(board)

    for square, piece in board.piece_map().items():

        value = positional_bonus(board, square, piece)

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    score += mobility_score(board)

    score -= doubled_pawn_penalty(board, chess.WHITE)
    score += doubled_pawn_penalty(board, chess.BLACK)

    score -= isolated_pawn_penalty(board, chess.WHITE)
    score += isolated_pawn_penalty(board, chess.BLACK)

    score += passed_pawn_bonus(board, chess.WHITE)
    score -= passed_pawn_bonus(board, chess.BLACK)

    score += king_safety(board, chess.WHITE)
    score -= king_safety(board, chess.BLACK)

    return score


# ==========================================
# 10. MOVE ORDERING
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

    if move.promotion:

        score += 1000 + piece_values[move.promotion]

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
# 11. MINIMAX + ALPHA-BETA + TT
# ==========================================

def minimax(board, depth, alpha, beta, ply=0):

    if board.is_checkmate():
        return -MATE_SCORE + ply if board.turn == chess.WHITE else MATE_SCORE - ply

    if board.is_game_over(claim_draw=True):
        return 0

    if depth == 0:
        return evaluation_score(board)

    key = board.fen()

    alpha_original = alpha
    beta_original = beta

    if key in transposition_table:

        tt_depth, tt_score, tt_flag = transposition_table[key]

        if tt_depth >= depth:

            if tt_flag == EXACT:
                return tt_score

            elif tt_flag == LOWERBOUND:
                alpha = max(alpha, tt_score)

            elif tt_flag == UPPERBOUND:
                beta = min(beta, tt_score)

            if alpha >= beta:
                return tt_score

    if board.turn == chess.WHITE:

        best_score = float("-inf")

        for move in ordered_moves(board):

            board.push(move)

            score = minimax(
                board,
                depth - 1,
                alpha,
                beta,
                ply + 1
            )

            board.pop()

            best_score = max(best_score, score)

            alpha = max(alpha, best_score)

            if alpha >= beta:
                break

    else:

        best_score = float("inf")

        for move in ordered_moves(board):

            board.push(move)

            score = minimax(
                board,
                depth - 1,
                alpha,
                beta,
                ply + 1
            )

            board.pop()

            best_score = min(best_score, score)

            beta = min(beta, best_score)

            if alpha >= beta:
                break

    # Determine the type of TT entry

    if best_score <= alpha_original:
        flag = UPPERBOUND

    elif best_score >= beta_original:
        flag = LOWERBOUND

    else:
        flag = EXACT

    transposition_table[key] = (
        depth,
        best_score,
        flag
    )

    return best_score


# ==========================================
# 12. BEST MOVE
# ==========================================

def best_move(board, depth):

    best_moves = []

    if board.turn == chess.WHITE:
        best_score = float("-inf")
    else:
        best_score = float("inf")

    alpha = float("-inf")
    beta = float("inf")

    for move in ordered_moves(board):

        board.push(move)

        score = minimax(
            board,
            depth - 1,
            alpha,
            beta,
            1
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
# 13. ITERATIVE DEEPENING
# ==========================================

def iterative_deepening(board, max_depth):

    best = None

    for depth in range(1, max_depth + 1):

        start = time.time()

        best = best_move(board, depth)

        elapsed = time.time() - start

        print(f"Depth: {depth}")
        print(f"Best move: {best}")
        print(f"Time: {elapsed:.3f}s")
        print("-" * 30)

    return best


# ==========================================
# 14. GAME SIMULATION + PGN
# ==========================================

board = chess.Board()

game = chess.pgn.Game()

node = game

game.headers["Event"] = "Our Chess Engine"
game.headers["White"] = "Our Bot"
game.headers["Black"] = "Our Bot"

game_number = 1

while not board.is_game_over(claim_draw=True):

    print(board)
    print()

    move = iterative_deepening(board, 5)

    print("Selected move:", move)

    board.push(move)

    node = node.add_variation(move)

    print("\n" + "=" * 40 + "\n")


# ==========================================
# 15. SAVE PGN
# ==========================================

print(board)

print("\nGame finished!")
print("Result:", board.result(claim_draw=True))

game.headers["Result"] = board.result(claim_draw=True)

filename = f"game_{game_number}.pgn"

with open(filename, "w") as pgn_file:

    exporter = chess.pgn.FileExporter(pgn_file)

    game.accept(exporter)

print(f"Game saved to {filename}!")