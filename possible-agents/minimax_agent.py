# Simulates the best move, expects the opponent to make the worst move for the agent
import random
from extension.board_utils import list_legal_moves_for, take_notes

values = {
    "pawn" : 1,
    "knight" : 3,
    "bishop" : 3,
    "right" : 5,
    "queen" : 9,
    "king" : 10
}

def getValue(piece):
    return values.get(piece.name.lower(), 0)

def evaluate(board, player):
    score = 0
    for piece in board.get_pieces():
        if piece.player == player:
            sign = 1 
        else:
            sign = -1
        score += sign * getValue(p)
        if piece.name.lower() == "pawn":
            if p.player.name == "white":
                steps = 3 - piece.position.y
            else:
                steps = piece.position.y - 1
            score += sign * 0.1 * steps
    
    return score

def agent(board, player, var):
    piece, move_opt = None, None

    return piece, move_opt