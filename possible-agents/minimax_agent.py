# Simulates the best move, expects the opponent to make the worst move for the agent
import random
from extension.board_utils import list_legal_moves_for, take_notes, copy_piece_move

values = {
    "pawn" : 1,
    "knight" : 3,
    "bishop" : 3,
    "right" : 5,
    "queen" : 9,
    "king" : 10
}

# Depth of minimax
DEPTH = 2

def getValue(piece):
    return values.get(piece.name.lower(), 0)

def evaluate(board, player):
    score = 0
    for piece in board.get_pieces():
        if piece.player == player:
            sign = 1 
        else:
            sign = -1
        score += sign * getValue(piece)
        if piece.name.lower() == "pawn":
            if piece.player.name == "white":
                steps = 3 - piece.position.y
            else:
                steps = piece.position.y - 1
            score += sign * 0.1 * steps
    
    return score

def simulate(board, piece, move):
    simBoard = board.clone()
    _, simPiece, simMove = copy_piece_move(simBoard, piece, move)
    simPiece.move(simMove)
    return simBoard

def minimax(board, depth, maximising, player):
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
        if maximising:
            best = -float("inf")
            for piece, move in moves:
                sim = simulate(board, piece, move)
                score = minimax(sim, depth - 1, not maximising, player)
                best = max(best, score)
            return best
        else:
            best = float("inf")
            for piece, move in moves:
                sim = simulate(board, piece, move)
                score = minimax(sim, depth - 1, not maximising, player)
                best = min(best, score)
            return best

def agent(board, player, var):
    piece, move_opt = None, None
    legal = list_legal_moves_for(board, player)
    if not legal:
        return None, None

    bestScore = -float("inf")
    bestPair = None, None
    for piece, move in legal:
        sim = simulate(board, piece, move)
        score = minimax(sim, DEPTH - 1, False, player)
        if score > bestScore:
            bestScore = score


    return bestPair# Simulates the best move, expects the opponent to make the worst move for the agent
import random
from extension.board_utils import list_legal_moves_for, take_notes, copy_piece_move

values = {
    "pawn" : 1,
    "knight" : 3,
    "bishop" : 3,
    "right" : 5,
    "queen" : 9,
    "king" : 10
}

# Depth of minimax
DEPTH = 2

def getValue(piece):
    return values.get(piece.name.lower(), 0)

def evaluate(board, player):
    score = 0
    for piece in board.get_pieces():
        if piece.player == player:
            sign = 1 
        else:
            sign = -1
        score += sign * getValue(piece)
        if piece.name.lower() == "pawn":
            if piece.player.name == "white":
                steps = 3 - piece.position.y
            else:
                steps = piece.position.y - 1
            score += sign * 0.1 * steps
    
    return score

def simulate(board, piece, move):
    simBoard = board.clone()
    _, simPiece, simMove = copy_piece_move(simBoard, piece, move)
    simPiece.move(simMove)
    return simBoard

def minimax(board, depth, maximising, player):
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
        if maximising:
            best = -float("inf")
            for piece, move in moves:
                sim = simulate(board, piece, move)
                score = minimax(sim, depth - 1, not maximising, player)
                best = max(best, score)
            return best
        else:
            best = float("inf")
            for piece, move in moves:
                sim = simulate(board, piece, move)
                score = minimax(sim, depth - 1, not maximising, player)
                best = min(best, score)
            return best

def agent(board, player, var):
    legal = list_legal_moves_for(board, player)
    if not legal:
        return None, None
    piece, move_opt = legal[0]

    bestScore = -float("inf")
    bestPair = None, None
    for piece, move in legal:
        sim = simulate(board, piece, move)
        score = minimax(sim, DEPTH - 1, False, player)
        if score > bestScore:
            bestScore = score
            bestPair = (piece, move)

    return bestPair