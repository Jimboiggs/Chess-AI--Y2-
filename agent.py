# Captures the best piece or does random move if no pieces can be taken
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

def agent(board, player, var):
    piece, move_opt = None, None
    bestMoves = {
        1 : None,
        3 : None,
        5 : None,
        9 : None,
        10 : None
    }
    print(f"Ply: {var[0]}")
    legal = list_legal_moves_for(board, player)
    if not legal:
        return None, None
    # piece, move_opt = random.choice(legal)

    captureCount = 0
    for piece, move in legal:
        if move.captures:
            for pos in move.captures:
                target = board[pos].piece
                value = getValue(target)
                bestMoves[value] = piece, move
                captureCount += 1

    if captureCount == 0:
        piece, move_opt = random.choice(legal)

    if bestMoves[10] != None:
        piece, move_opt = bestMoves[10]
    elif bestMoves[9] != None:
        piece, move_opt = bestMoves[9]
    elif bestMoves[5] != None:
        piece, move_opt = bestMoves[5]
    elif bestMoves[3] != None:
            piece, move_opt = bestMoves[3]
    elif bestMoves[1] != None:
            piece, move_opt = bestMoves[1]

    return piece, move_opt