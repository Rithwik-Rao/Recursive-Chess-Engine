import chess
import random
import chess.pgn

board = chess.Board()

game = chess.pgn.Game()
node = game

piece_values = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9
}


def evaluation_score(board):

    score = 0

    for square, piece in board.piece_map().items():

        value = piece_values.get(piece.piece_type, 0)

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    return score


def minimax(board, depth):

    if depth == 0 or board.is_game_over():
        return evaluation_score(board)

    if board.turn == chess.WHITE:

        best_score = float("-inf")

        for move in board.legal_moves:

            board.push(move)

            score = minimax(board, depth - 1)

            board.pop()

            best_score = max(best_score, score)

        return best_score

    else:

        best_score = float("inf")

        for move in board.legal_moves:

            board.push(move)

            score = minimax(board, depth - 1)

            board.pop()

            best_score = min(best_score, score)

        return best_score


def best_move(board, depth):

    best_moves = []
    best_score = None

    for move in board.legal_moves:

        board.push(move)

        score = minimax(board, depth - 1)

        board.pop()

        if board.turn == chess.WHITE:

            if best_score is None or score > best_score:
                best_score = score
                best_moves = [move]

            elif score == best_score:
                best_moves.append(move)

        else:

            if best_score is None or score < best_score:
                best_score = score
                best_moves = [move]

            elif score == best_score:
                best_moves.append(move)

    return random.choice(best_moves)

nmoves=1

while not board.is_game_over():

    print(board)

    move = best_move(board, 4)

    print("Selected:", move)

    board.push(move)

    node = node.add_variation(move)
    nmoves+=1

    print("\n")

print(board)
print(nmoves)
print("Result:", board.result())
print(board.outcome())



game.headers["Event"] = "Our Chess Bot"
game.headers["White"] = "Minimax Bot"
game.headers["Black"] = "Minimax Bot"
game.headers["Result"] = board.result()
with open("game.pgn", "w") as pgn_file:
    exporter = chess.pgn.FileExporter(pgn_file)
    game.accept(exporter)


# import chess

# while not board.is_game_over():

#     print(board)

#     move = best_move(board, 3)

#     print("Selected:", move)

#     board.push(move)

#     node = node.add_variation(move)

#     print("\n")

# print(board)
# print("Result:", board.result())



# print("Game saved to game.pgn!")