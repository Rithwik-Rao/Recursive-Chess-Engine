import chess
import chess.pgn
import random
import time


# ==================================================
# 1. CONFIGURATION
# ==================================================

MAX_DEPTH = 3
MAX_QPLY = 16
MAX_PLY = 64
MAX_TT_ENTRIES = 200000

MATE_SCORE = 100000
MATE_THRESHOLD = MATE_SCORE - MAX_PLY

piece_values = {
    chess.PAWN: 100,
    chess.KNIGHT: 300,
    chess.BISHOP: 300,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0
}

EXACT = 0
LOWERBOUND = 1
UPPERBOUND = 2


# ==================================================
# 2. TRANSPOSITION TABLE + ZOBRIST HASHING
# ==================================================

rng = random.Random(2026)

Z_PIECES = {
    color: {
        piece_type: [
            rng.getrandbits(64)
            for _ in range(64)
        ]
        for piece_type in range(1, 7)
    }
    for color in [chess.WHITE, chess.BLACK]
}

Z_SIDE = rng.getrandbits(64)

Z_CASTLING = {
    (color, side): rng.getrandbits(64)
    for color in [chess.WHITE, chess.BLACK]
    for side in ["K", "Q"]
}

Z_EP = [
    rng.getrandbits(64)
    for _ in range(8)
]

transposition_table = {}


def zobrist_hash(board):

    h = 0

    for square, piece in board.piece_map().items():

        h ^= Z_PIECES[
            piece.color
        ][
            piece.piece_type
        ][
            square
        ]

    if board.turn == chess.BLACK:
        h ^= Z_SIDE

    for color in [chess.WHITE, chess.BLACK]:

        if board.has_kingside_castling_rights(color):
            h ^= Z_CASTLING[(color, "K")]

        if board.has_queenside_castling_rights(color):
            h ^= Z_CASTLING[(color, "Q")]

    if board.has_legal_en_passant():
        h ^= Z_EP[chess.square_file(board.ep_square)]

    return h


def get_position_key(board):

    return (
        zobrist_hash(board),
        board.halfmove_clock
    )


def score_to_tt(score, ply):

    if score >= MATE_THRESHOLD:
        return score + ply

    if score <= -MATE_THRESHOLD:
        return score - ply

    return score


def score_from_tt(score, ply):

    if score >= MATE_THRESHOLD:
        return score - ply

    if score <= -MATE_THRESHOLD:
        return score + ply

    return score


def store_tt(key, depth, score, flag, best_move, ply):

    if len(transposition_table) >= MAX_TT_ENTRIES:
        if key not in transposition_table:
            transposition_table.clear()

    existing = transposition_table.get(key)

    if existing is not None:

        if existing[0] > depth and flag != EXACT:
            return

    transposition_table[key] = (
        depth,
        score_to_tt(score, ply),
        flag,
        best_move
    )


# ==================================================
# 3. SEARCH STATISTICS
# ==================================================

search_stats = {
    "nodes": 0,
    "qnodes": 0,
    "beta_cutoffs": 0,
    "q_beta_cutoffs": 0,
    "tt_hits": 0,
    "tt_cutoffs": 0
}


# ==================================================
# 4. KILLER + HISTORY HEURISTICS
# ==================================================

killers = [[None, None] for _ in range(MAX_PLY)]

history_table = {}


def store_killer(move, ply):

    if ply >= MAX_PLY:
        return

    if killers[ply][0] == move:
        return

    killers[ply][1] = killers[ply][0]
    killers[ply][0] = move


def update_history(board, move, depth):

    key = (
        board.turn,
        move.from_square,
        move.to_square
    )

    history_table[key] = min(
        history_table.get(key, 0) + depth * depth,
        1000000
    )


# ==================================================
# 5. MATERIAL EVALUATION
# ==================================================

def material_score(board):

    score = 0

    for square, piece in board.piece_map().items():

        value = piece_values[piece.piece_type]

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    return score


# ==================================================
# 6. POSITIONAL EVALUATION
# ==================================================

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


# ==================================================
# 7. MOBILITY EVALUATION
# ==================================================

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


# ==================================================
# 8. PAWN STRUCTURE
# ==================================================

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

            if abs(enemy_file - file) > 1:
                continue

            if color == chess.WHITE and enemy_rank > rank:
                is_passed = False
                break

            if color == chess.BLACK and enemy_rank < rank:
                is_passed = False
                break

        if is_passed:

            advancement = (
                rank if color == chess.WHITE
                else 7 - rank
            )

            bonus += advancement * 15

    return bonus


# ==================================================
# 9. KING SAFETY
# ==================================================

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


# ==================================================
# 10. COMPLETE EVALUATION
# ==================================================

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


# ==================================================
# 11. TERMINAL POSITION DETECTION
# ==================================================

def terminal_score(board, ply):

    if board.is_checkmate():

        if board.turn == chess.WHITE:
            return -MATE_SCORE + ply

        return MATE_SCORE - ply

    if (
        board.is_stalemate()
        or board.is_insufficient_material()
        or board.is_seventyfive_moves()
    ):
        return 0

    return None


# ==================================================
# 12. MOVE ORDERING
# ==================================================

def move_priority(board, move, ply=0, tt_move=None):

    if tt_move is not None and move == tt_move:
        return 2000000

    score = 0

    if board.is_capture(move):

        attacker = board.piece_at(move.from_square)

        if board.is_en_passant(move):
            victim_value = piece_values[chess.PAWN]

        else:
            victim = board.piece_at(move.to_square)
            victim_value = piece_values[victim.piece_type]

        attacker_value = piece_values[attacker.piece_type]

        score += 1000000 + 10 * victim_value - attacker_value

    if move.promotion:

        score += 900000 + piece_values[move.promotion]

    quiet = (
        not board.is_capture(move)
        and move.promotion is None
    )

    if quiet:

        if ply < MAX_PLY:

            if move == killers[ply][0]:
                score += 800000

            elif move == killers[ply][1]:
                score += 700000

        key = (
            board.turn,
            move.from_square,
            move.to_square
        )

        score += history_table.get(key, 0)

    if board.gives_check(move):
        score += 50000

    return score


def ordered_moves(board, ply=0, tt_move=None):

    moves = list(board.legal_moves)

    if tt_move not in moves:
        tt_move = None

    moves.sort(
        key=lambda move: move_priority(
            board,
            move,
            ply,
            tt_move
        ),
        reverse=True
    )

    return moves


# ==================================================
# 13. QUIESCENCE SEARCH
# ==================================================

def quiescence(board, alpha, beta, ply=0, qply=0):

    search_stats["qnodes"] += 1

    terminal = terminal_score(board, ply)

    if terminal is not None:
        return terminal

    in_check = board.is_check()

    # Safety limit
    if qply >= MAX_QPLY and not in_check:
        return evaluation_score(board)

    # At the limit, still examine legal evasions.
    if qply >= MAX_QPLY and in_check:

        best_score = (
            float("-inf")
            if board.turn == chess.WHITE
            else float("inf")
        )

        for move in board.legal_moves:

            board.push(move)

            child_terminal = terminal_score(board, ply + 1)

            if child_terminal is not None:
                score = child_terminal
            else:
                score = evaluation_score(board)

            board.pop()

            if board.turn == chess.WHITE:
                best_score = max(best_score, score)
            else:
                best_score = min(best_score, score)

        return best_score

    # Stand-pat evaluation
    if not in_check:

        stand_pat = evaluation_score(board)

        if board.turn == chess.WHITE:

            if stand_pat >= beta:
                search_stats["q_beta_cutoffs"] += 1
                return stand_pat

            alpha = max(alpha, stand_pat)

        else:

            if stand_pat <= alpha:
                search_stats["q_beta_cutoffs"] += 1
                return stand_pat

            beta = min(beta, stand_pat)

        best_score = stand_pat

    else:

        best_score = (
            float("-inf")
            if board.turn == chess.WHITE
            else float("inf")
        )

    moves = list(board.legal_moves)

    if not in_check:

        moves = [
            move for move in moves
            if board.is_capture(move) or move.promotion
        ]

    moves.sort(
        key=lambda move: move_priority(board, move, ply),
        reverse=True
    )

    for move in moves:

        board.push(move)

        score = quiescence(
            board,
            alpha,
            beta,
            ply + 1,
            qply + 1
        )

        board.pop()

        if board.turn == chess.WHITE:

            best_score = max(best_score, score)

            alpha = max(alpha, best_score)

        else:

            best_score = min(best_score, score)

            beta = min(beta, best_score)

        if alpha >= beta:

            search_stats["q_beta_cutoffs"] += 1
            break

    return best_score


# ==================================================
# 14. MINIMAX + ALPHA-BETA + TRANSPOSITION TABLE
# ==================================================

def minimax(board, depth, alpha, beta, ply=0):

    search_stats["nodes"] += 1

    terminal = terminal_score(board, ply)

    if terminal is not None:
        return terminal

    if depth <= 0:

        return quiescence(
            board,
            alpha,
            beta,
            ply
        )

    key = get_position_key(board)

    alpha_original = alpha
    beta_original = beta

    tt_move = None

    # Transposition table lookup
    if key in transposition_table:

        entry = transposition_table[key]

        tt_depth, tt_score, tt_flag, tt_move = entry

        tt_score = score_from_tt(tt_score, ply)

        search_stats["tt_hits"] += 1

        if tt_depth >= depth:

            if tt_flag == EXACT:
                return tt_score

            elif tt_flag == LOWERBOUND:
                alpha = max(alpha, tt_score)

            elif tt_flag == UPPERBOUND:
                beta = min(beta, tt_score)

            if alpha >= beta:

                search_stats["tt_cutoffs"] += 1

                return tt_score

    if board.turn == chess.WHITE:

        best_score = float("-inf")

        for move in ordered_moves(board, ply, tt_move):

            board.push(move)

            score = minimax(
                board,
                depth - 1,
                alpha,
                beta,
                ply + 1
            )

            board.pop()

            if score > best_score:
                best_score = score

            alpha = max(alpha, best_score)

            if alpha >= beta:

                search_stats["beta_cutoffs"] += 1

                if (
                    not board.is_capture(move)
                    and move.promotion is None
                ):

                    store_killer(move, ply)
                    update_history(board, move, depth)

                break

    else:

        best_score = float("inf")

        for move in ordered_moves(board, ply, tt_move):

            board.push(move)

            score = minimax(
                board,
                depth - 1,
                alpha,
                beta,
                ply + 1
            )

            board.pop()

            if score < best_score:
                best_score = score

            beta = min(beta, best_score)

            if alpha >= beta:

                search_stats["beta_cutoffs"] += 1

                if (
                    not board.is_capture(move)
                    and move.promotion is None
                ):

                    store_killer(move, ply)
                    update_history(board, move, depth)

                break

    # Determine TT entry type
    if best_score <= alpha_original:
        flag = UPPERBOUND

    elif best_score >= beta_original:
        flag = LOWERBOUND

    else:
        flag = EXACT

    store_tt(
        key,
        depth,
        best_score,
        flag,
        move if "move" in locals() else None,
        ply
    )

    return best_score


# ==================================================
# 15. BEST MOVE
# ==================================================

def best_move(board, depth, previous_best=None):

    search_stats["nodes"] += 1

    best_moves = []

    best_score = (
        float("-inf")
        if board.turn == chess.WHITE
        else float("inf")
    )

    key = get_position_key(board)

    tt_move = None

    if key in transposition_table:
        tt_move = transposition_table[key][3]

    preferred = previous_best if previous_best is not None else tt_move

    # Full search window for every root candidate.
    # This gives us comparable root scores.

    for move in ordered_moves(board, 0, preferred):

        board.push(move)

        score = minimax(
            board,
            depth - 1,
            float("-inf"),
            float("inf"),
            1
        )

        board.pop()

        if board.turn == chess.WHITE:

            if score > best_score:

                best_score = score
                best_moves = [move]

            elif score == best_score:
                best_moves.append(move)

        else:

            if score < best_score:

                best_score = score
                best_moves = [move]

            elif score == best_score:
                best_moves.append(move)

    if not best_moves:
        return None

    selected = random.choice(best_moves)

    store_tt(
        key,
        depth,
        best_score,
        EXACT,
        selected,
        0
    )

    return selected


# ==================================================
# 16. ITERATIVE DEEPENING
# ==================================================

def iterative_deepening(board, max_depth):

    global killers

    best = None

    # Reset killer moves for a fresh root search.
    # History and transposition information are retained.
    killers = [[None, None] for _ in range(MAX_PLY)]

    for depth in range(1, max_depth + 1):

        before = search_stats.copy()

        start = time.perf_counter()

        current_best = best_move(
            board,
            depth,
            best
        )

        elapsed = time.perf_counter() - start

        if current_best is not None:
            best = current_best

        nodes = search_stats["nodes"] - before["nodes"]

        qnodes = search_stats["qnodes"] - before["qnodes"]

        cutoffs = (
            search_stats["beta_cutoffs"]
            - before["beta_cutoffs"]
        )

        qcutoffs = (
            search_stats["q_beta_cutoffs"]
            - before["q_beta_cutoffs"]
        )

        tt_hits = search_stats["tt_hits"] - before["tt_hits"]

        tt_cutoffs = (
            search_stats["tt_cutoffs"]
            - before["tt_cutoffs"]
        )

        total_nodes = nodes + qnodes

        nps = int(total_nodes / elapsed) if elapsed > 0 else 0

        print(f"\nDepth: {depth}")
        print(f"Best move: {best}")
        print(f"Nodes: {nodes}")
        print(f"Quiescence nodes: {qnodes}")
        print(f"Beta cutoffs: {cutoffs}")
        print(f"Q-Beta cutoffs: {qcutoffs}")
        print(f"TT hits: {tt_hits}")
        print(f"TT cutoffs: {tt_cutoffs}")
        print(f"Time: {elapsed:.3f}s")
        print(f"NPS: {nps}")
        print("-" * 40)

    return best


# ==================================================
# 17. RESET ENGINE STATE
# ==================================================

def reset_search_state():

    global killers

    transposition_table.clear()
    history_table.clear()

    killers = [[None, None] for _ in range(MAX_PLY)]

    for key in search_stats:
        search_stats[key] = 0


# ==================================================
# 18. SELF-PLAY + PGN RECORDING
# ==================================================

def self_play_game():

    board = chess.Board()

    game = chess.pgn.Game()

    node = game

    game.headers["Event"] = "Our Chess Engine"
    game.headers["White"] = "Our Bot"
    game.headers["Black"] = "Our Bot"

    move_number = 0

    while not board.is_game_over(claim_draw=True):

        print(board)
        print()

        move = iterative_deepening(board, MAX_DEPTH)

        if move is None:
            break

        print("Selected:", move)

        board.push(move)

        node = node.add_variation(move)

        move_number += 1

        print(f"Move number: {move_number}")
        print("=" * 45)

    print(board)

    result = board.result(claim_draw=True)

    print("\nGame finished!")
    print("Result:", result)

    game.headers["Result"] = result

    filename = "self_play.pgn"

    with open(filename, "w") as pgn_file:

        exporter = chess.pgn.FileExporter(pgn_file)

        game.accept(exporter)

    print(f"Saved: {filename}")


# ==================================================
# 19. MAIN
# ==================================================

if __name__ == "__main__":
    self_play_game()