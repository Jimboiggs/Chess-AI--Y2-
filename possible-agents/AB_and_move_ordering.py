# Simulates the best move, expects the opponent to make the worst move for the agent (now with alpha-beta pruning and move ordering)
from extension.board_utils import list_legal_moves_for, take_notes, copy_piece_move
import time
import random

values = {
    "pawn" : 1,
    "knight" : 3,
    "bishop" : 3,
    "right" : 7,
    "queen" : 9,
    "king" : 10
}

def getValue(piece):
    return values.get(piece.name.lower(), 0)

def moveScore(board, piece, move):
    score = 0

    for pos in move.captures:
        victim = board[pos].piece
        if victim is not None:
            score += 10 * getValue(victim)
            score -= min(getValue(piece), 9)

    if piece.name.lower() == "pawn":
        if piece.player.name == "white" and move.position.y == 0:
            score += 100
        elif piece.player.name == "black" and move.position.y == 4:
            score += 100

    return score

def evaluate(board, player):
    score = 0
    myKing = None
    for piece in board.get_pieces():
        if piece.name.lower() == "king" and piece.player == player:
            myKing = piece.position

    for piece in board.get_pieces():
        name = piece.name.lower()
        if piece.player == player:
            sign = 1
        else:
            sign = -1
        score += sign * getValue(piece)

        if name == "pawn":
            if piece.player.name == "white":
                steps = 3 - piece.position.y
            else:
                steps = piece.position.y - 1
            if steps >= 2:
                score += sign * 1.0
            else:
                score += sign * 0.15 * steps

        elif sign == -1 and name != "king" and myKing is not None:
            d = max(abs(piece.position.x - myKing.x), abs(piece.position.y - myKing.y))
            if d <= 2:
                score -= 0.04 * getValue(piece) * (3 - d)

    return score

def simulate(board, piece, move):
    simBoard = board.clone()
    _, simPiece, simMove = copy_piece_move(simBoard, piece, move)
    simPiece.move(simMove)
    return simBoard

class OutOfTime(Exception):
    pass

def minimax(board, depth, maximising, player, deadline, alpha, beta):
    if time.perf_counter() > deadline:
        raise OutOfTime
    side = board.current_player
    moves = list_legal_moves_for(board, side)
    if not moves:
        if side == player:
            return -10000
        else:
            return 10000
    elif depth == 0:
        return evaluate(board, player)
    else:
        moves.sort(key=lambda pm: moveScore(board, pm[0], pm[1]), reverse=True)
        if maximising:
            best = -float("inf")
            for piece, move in moves:
                sim = simulate(board, piece, move)
                score = minimax(sim, depth - 1, not maximising, player, deadline, alpha, beta)
                best = max(best, score)
                alpha = max(alpha, best)
                if beta <= alpha:
                    break
            return best
        else:
            best = float("inf")
            for piece, move in moves:
                sim = simulate(board, piece, move)
                score = minimax(sim, depth - 1, not maximising, player, deadline, alpha, beta)
                best = min(best, score)
                beta = min(beta, best)
                if beta <= alpha:
                    break
            return best

def agent(board, player, var):
    budget = var[1]
    seconds = min(budget * 0.5, 7.0)
    if var[0] > 40:
        seconds = 3.0
    deadline = time.perf_counter() + seconds
    legal = list_legal_moves_for(board, player)
    if not legal:
        return None, None
    random.shuffle(legal)

    depthBestScore = -float("inf")
    depth = 1
    bestPair = legal[0]
    alpha = -float("inf")
    beta = float("inf")
    try:
        while True:
            depthBestScore = -float("inf")
            depthBestPair = None
            alpha = -float("inf")
            beta = float("inf")
            for piece, move in legal:
                sim = simulate(board, piece, move)
                score = minimax(sim, depth - 1, False, player, deadline, alpha, beta)
                if score > depthBestScore:
                    depthBestScore = score
                    depthBestPair = piece, move
                alpha = max(alpha, depthBestScore)
            bestPair = depthBestPair
            legal.remove(bestPair)
            legal.insert(0, bestPair)
            if depthBestScore >= 10000 or depth >= 30:
                break
            depth += 1
    except OutOfTime:
        pass
    return bestPair