# Simulates the best move, expects the opponent to make the worst move for the agent (now with alpha-beta pruning move ordering, and improved timings and evaluation function)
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

boardSize = 5

knightJumps = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)]
straightDirections = [(1, 0), (-1, 0), (0, 1), (0, -1)]
diagonalDirections = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
kingSteps = straightDirections + diagonalDirections

jumpingPieces = {"knight": knightJumps, "right": knightJumps, "king": kingSteps}

slidingPieces = {
    "right": straightDirections,
    "bishop": diagonalDirections,
    "queen": straightDirections + diagonalDirections,
}

def onBoard(x, y):
    return 0 <= x < boardSize and 0 <= y < boardSize

def recordAttack(attackedSquares, square, attackerValue):
    if square not in attackedSquares or attackerValue < attackedSquares[square]:
        attackedSquares[square] = attackerValue

def attackMap(pieces, occupied):
    attackedSquares = {}

    for name, x, y, isWhite in pieces:
        if name == "king":
            attackerValue = 100
        else:
            attackerValue = values[name]

        if name == "pawn":
            forward = -1 if isWhite else 1
            jumps = [(-1, forward), (1, forward)]
        else:
            jumps = jumpingPieces.get(name, [])

        for dx, dy in jumps:
            if onBoard(x + dx, y + dy):
                recordAttack(attackedSquares, (x + dx, y + dy), attackerValue)

        for dx, dy in slidingPieces.get(name, []):
            nextX = x + dx
            nextY = y + dy
            while onBoard(nextX, nextY):
                recordAttack(attackedSquares, (nextX, nextY), attackerValue)
                if (nextX, nextY) in occupied:
                    break
                nextX = nextX + dx
                nextY = nextY + dy

    return attackedSquares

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

def sideScore(pieces, ownAttacks, enemyAttacks, occupied, hasTurn):
    score = 0
    dangers = []

    for name, x, y, isWhite in pieces:
        pieceValue = values[name]
        score = score + pieceValue

        if name == "pawn":
            if isWhite:
                steps = 3 - y
                ahead = (x, y - 1)
            else:
                steps = y - 1
                ahead = (x, y + 1)
            if steps >= 2:
                if ahead in occupied:
                    score = score + 0.4
                else:
                    score = score + 1.5
            else:
                score = score + 0.15 * steps

        if name != "king" and (x, y) in enemyAttacks:
            cheapestAttacker = enemyAttacks[(x, y)]
            if (x, y) not in ownAttacks:
                dangers.append(pieceValue)
            elif cheapestAttacker < pieceValue:
                dangers.append(pieceValue - cheapestAttacker)

    if dangers:
        if hasTurn:
            score = score - 0.8 * (sum(dangers) - max(dangers))
        else:
            score = score - 0.8 * max(dangers)

    return score


def evaluate(board, player):
    occupied = set()
    myPieces = []
    theirPieces = []

    for piece in board.get_pieces():
        occupied.add((piece.position.x, piece.position.y))
        entry = (piece.name.lower(), piece.position.x, piece.position.y, piece.player.name == "white")
        if piece.player == player:
            myPieces.append(entry)
        else:
            theirPieces.append(entry)

    myAttacks = attackMap(myPieces, occupied)
    theirAttacks = attackMap(theirPieces, occupied)
    myTurn = board.current_player == player

    return sideScore(myPieces, myAttacks, theirAttacks, occupied, myTurn) - sideScore(theirPieces, theirAttacks, myAttacks, occupied, not myTurn)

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

gameClock = {"start": None, "lastPly": 0}


def thinkingTime(budget, ply):
    now = time.perf_counter()
    if gameClock["start"] is None or ply <= gameClock["lastPly"]:
        gameClock["start"] = now
    gameClock["lastPly"] = ply

    secondsLeft = 300 - 25 - (now - gameClock["start"])
    seconds = min(budget * 0.5, 7.0)
    if ply > 40:
        seconds = min(seconds, 3.0)
    seconds = min(seconds, secondsLeft / 12)
    return min(max(seconds, 0.5), budget * 0.5)

def agent(board, player, var):
    deadline = time.perf_counter() + thinkingTime(var[1], var[0])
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
    except Exception:
        pass
    return bestPair