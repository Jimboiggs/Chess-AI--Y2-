# Minimax with alpha-beta pruning, move ordering, iterative deepening, an improved evaluation function and timings.
# The search now runs on a fast board (a plain list of 25 squares) instead of copying chessmaker boards,
# so it can look several moves further ahead in the same time.
# A transposition table remembers positions already searched, so repeated positions are not searched twice.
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

WHITE = 1
BLACK = -1

def onBoard(x, y):
    return 0 <= x < boardSize and 0 <= y < boardSize


# ======================================================================================
# FAST BOARD
# A position is stored as a list of 25 numbers, one per square: squareIndex = y * 5 + x.
#   0 = empty square
#   pieceCodes below give the piece type; white pieces are positive and black pieces are negative
#   (so +5 is a white queen and -5 is a black queen).
# Copying a list of 25 numbers is far quicker than cloning a chessmaker board.
# ======================================================================================

pieceCodes = {"pawn": 1, "knight": 2, "bishop": 3, "right": 4, "queen": 5, "king": 6}
pieceNames = {code: name for name, code in pieceCodes.items()}
PAWN, KNIGHT, BISHOP, RIGHT, QUEEN, KING = 1, 2, 3, 4, 5, 6


def squareIndex(x, y):
    return y * boardSize + x


def squareXY(index):
    return index % boardSize, index // boardSize


# For every square, the squares a knight (or a right's L-jump) and a king can reach.
# Worked out once when the file loads, so the search never repeats this work.
knightTargets = [[squareIndex(x + dx, y + dy) for dx, dy in knightJumps if onBoard(x + dx, y + dy)]
                 for y in range(boardSize) for x in range(boardSize)]
kingTargets = [[squareIndex(x + dx, y + dy) for dx, dy in kingSteps if onBoard(x + dx, y + dy)]
               for y in range(boardSize) for x in range(boardSize)]


def buildRays(directions):
    # rays[square] = one list per direction, holding the squares in that direction out to the edge
    rays = []
    for y in range(boardSize):
        for x in range(boardSize):
            squareRays = []
            for dx, dy in directions:
                ray = []
                nextX, nextY = x + dx, y + dy
                while onBoard(nextX, nextY):
                    ray.append(squareIndex(nextX, nextY))
                    nextX, nextY = nextX + dx, nextY + dy
                squareRays.append(ray)
            rays.append(squareRays)
    return rays


straightRays = buildRays(straightDirections)
diagonalRays = buildRays(diagonalDirections)


class FastBoard:
    # squares      : the 25 piece codes
    # sideToMove   : WHITE (1) or BLACK (-1)
    # unmovedPawns : set of squares holding a pawn that has never moved (it may step two squares)
    # enPassant    : (squareToLandOn, squareOfPawnTaken) if an en passant capture is possible right now, else None
    __slots__ = ("squares", "sideToMove", "unmovedPawns", "enPassant")

    def __init__(self, squares, sideToMove, unmovedPawns, enPassant):
        self.squares = squares
        self.sideToMove = sideToMove
        self.unmovedPawns = unmovedPawns
        self.enPassant = enPassant


def toFastBoard(board):
    # Copy the chessmaker board we are given into a FastBoard.
    squares = [0] * (boardSize * boardSize)
    unmovedPawns = set()
    enPassant = None
    for piece in board.get_pieces():
        name = piece.name.lower()
        square = squareIndex(piece.position.x, piece.position.y)
        colour = WHITE if piece.player.name == "white" else BLACK
        squares[square] = pieceCodes[name] * colour
        if name == "pawn":
            if getattr(piece, "_moved_turns_ago", 0) == -1:            # chessmaker uses -1 for "never moved"
                unmovedPawns.add(square)
            lastPosition = getattr(piece, "_last_position", None)
            movedRecently = 0 <= getattr(piece, "_moved_turns_ago", -1) <= 1
            if lastPosition is not None and movedRecently and piece.player != board.current_player:
                lastSquare = squareIndex(lastPosition.x, lastPosition.y)
                if abs(lastSquare - square) == 2 * boardSize:            # it just stepped two squares
                    enPassant = ((lastSquare + square) // 2, square)
    sideToMove = WHITE if board.current_player.name == "white" else BLACK
    return FastBoard(squares, sideToMove, unmovedPawns, enPassant)


def isAttacked(squares, square, bySide):
    # Can side `bySide` capture on `square`?  Look outward from the square, so we never generate whole move lists.
    for target in knightTargets[square]:
        if squares[target] == KNIGHT * bySide or squares[target] == RIGHT * bySide:
            return True
    for target in kingTargets[square]:
        if squares[target] == KING * bySide:
            return True
    for ray in straightRays[square]:
        for target in ray:
            if squares[target] != 0:
                if squares[target] == RIGHT * bySide or squares[target] == QUEEN * bySide:
                    return True
                break
    for ray in diagonalRays[square]:
        for target in ray:
            if squares[target] != 0:
                if squares[target] == BISHOP * bySide or squares[target] == QUEEN * bySide:
                    return True
                break
    x, y = squareXY(square)
    pawnY = y + 1 if bySide == WHITE else y - 1          # white pawns attack upwards, so they stand one row below
    if 0 <= pawnY < boardSize:
        for pawnX in (x - 1, x + 1):
            if 0 <= pawnX < boardSize and squares[squareIndex(pawnX, pawnY)] == PAWN * bySide:
                return True
    return False


# A move is a tuple: (fromSquare, toSquare, capturedSquare, promotes)
#   capturedSquare is -1 when nothing is captured (it differs from toSquare only for en passant)
#   promotes is True when a pawn reaches the last row and becomes a queen

def possibleMoves(board):
    # Every move for the side to move, before checking whether it leaves our own king in check.
    squares = board.squares
    side = board.sideToMove
    moves = []
    for fromSquare in range(boardSize * boardSize):
        piece = squares[fromSquare]
        if piece * side <= 0:                            # empty, or an enemy piece
            continue
        pieceType = abs(piece)

        if pieceType == PAWN:
            x, y = squareXY(fromSquare)
            forward = -1 if side == WHITE else 1
            lastRow = 0 if side == WHITE else boardSize - 1
            steps = 2 if fromSquare in board.unmovedPawns else 1
            nextY = y
            for _ in range(steps):
                nextY = nextY + forward
                if not 0 <= nextY < boardSize or squares[squareIndex(x, nextY)] != 0:
                    break
                moves.append((fromSquare, squareIndex(x, nextY), -1, nextY == lastRow))
            nextY = y + forward
            if 0 <= nextY < boardSize:
                for nextX in (x - 1, x + 1):
                    if 0 <= nextX < boardSize:
                        target = squareIndex(nextX, nextY)
                        if squares[target] * side < 0:                                   # enemy piece diagonally ahead
                            moves.append((fromSquare, target, target, nextY == lastRow))
                        elif board.enPassant is not None and board.enPassant[0] == target:
                            moves.append((fromSquare, target, board.enPassant[1], False))
            continue

        if pieceType == KNIGHT or pieceType == RIGHT or pieceType == KING:
            targets = kingTargets[fromSquare] if pieceType == KING else knightTargets[fromSquare]
            for target in targets:
                if squares[target] * side <= 0:          # empty or enemy
                    moves.append((fromSquare, target, target if squares[target] != 0 else -1, False))

        rays = []
        if pieceType == RIGHT or pieceType == QUEEN:
            rays = rays + straightRays[fromSquare]
        if pieceType == BISHOP or pieceType == QUEEN:
            rays = rays + diagonalRays[fromSquare]
        for ray in rays:
            for target in ray:
                if squares[target] * side > 0:           # our own piece blocks the way
                    break
                moves.append((fromSquare, target, target if squares[target] != 0 else -1, False))
                if squares[target] != 0:                 # captured an enemy piece: the ray stops here
                    break
    return moves


def simulate(board, move):
    # Return a NEW board after the move; the original board is left unchanged.
    fromSquare, toSquare, capturedSquare, promotes = move
    squares = board.squares[:]
    piece = squares[fromSquare]
    squares[fromSquare] = 0
    if capturedSquare >= 0:
        squares[capturedSquare] = 0
    squares[toSquare] = QUEEN * board.sideToMove if promotes else piece

    unmovedPawns = board.unmovedPawns
    if fromSquare in unmovedPawns or capturedSquare in unmovedPawns:
        unmovedPawns = unmovedPawns - {fromSquare, capturedSquare}

    enPassant = None
    if abs(piece) == PAWN and abs(toSquare - fromSquare) == 2 * boardSize:
        enPassant = ((fromSquare + toSquare) // 2, toSquare)
    return FastBoard(squares, -board.sideToMove, unmovedPawns, enPassant)


def legalMoves(board):
    # possibleMoves, minus any move that leaves our own king attacked.
    side = board.sideToMove
    ownKing = KING * side
    kingSquare = board.squares.index(ownKing) if ownKing in board.squares else -1
    moves = []
    for move in possibleMoves(board):
        after = simulate(board, move)
        squareToCheck = move[1] if move[0] == kingSquare else kingSquare
        if squareToCheck < 0 or not isAttacked(after.squares, squareToCheck, -side):
            moves.append(move)
    return moves


# ======================================================================================
# EVALUATION (attackMap and sideScore are unchanged; only evaluate reads the fast board)
# ======================================================================================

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

def moveScore(board, move):
    # Move ordering: captures of valuable pieces with cheap pieces first, then promotions.
    fromSquare, toSquare, capturedSquare, promotes = move
    score = 0

    if capturedSquare >= 0:
        victim = pieceNames[abs(board.squares[capturedSquare])]
        attacker = pieceNames[abs(board.squares[fromSquare])]
        score += 10 * values[victim]
        score -= min(values[attacker], 9)

    if promotes:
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

    for square in range(boardSize * boardSize):
        piece = board.squares[square]
        if piece == 0:
            continue
        x, y = squareXY(square)
        occupied.add((x, y))
        entry = (pieceNames[abs(piece)], x, y, piece > 0)
        if (piece > 0) == (player == WHITE):
            myPieces.append(entry)
        else:
            theirPieces.append(entry)

    myAttacks = attackMap(myPieces, occupied)
    theirAttacks = attackMap(theirPieces, occupied)
    myTurn = board.sideToMove == player

    return sideScore(myPieces, myAttacks, theirAttacks, occupied, myTurn) - sideScore(theirPieces, theirAttacks, myAttacks, occupied, not myTurn)


# ======================================================================================
# SEARCH (the same minimax as before; it now works on FastBoards)
# ======================================================================================

class OutOfTime(Exception):
    pass


# ======================================================================================
# TRANSPOSITION TABLE
# The same position is often reached by different move orders (e.g. knight out then pawn, or pawn then knight).
# We remember each position's result so it is only searched once per move.
#   EXACT    : the stored score is the true minimax score
#   AT_LEAST : the search was cut off high, so the true score is at least the stored score
#   AT_MOST  : the search was cut off low, so the true score is at most the stored score
# ======================================================================================

EXACT, AT_LEAST, AT_MOST = 0, 1, 2
transpositionTable = {}
MAX_TABLE_SIZE = 400000            # cleared if it grows past this, to keep memory small


def positionKey(board, player):
    # player is included because scores are stored from that side's point of view,
    # so two games running at the same time can never read each other's results
    return (tuple(board.squares), board.sideToMove, frozenset(board.unmovedPawns), board.enPassant, player)


def rememberResult(key, depth, best, bestMove, searchAlpha, searchBeta):
    # Store the result of a search, labelled with what kind of score it is, then return the score.
    if abs(best) >= 10000:         # winning/losing scores depend on the distance to mate, so they are not stored
        return best
    if best <= searchAlpha:
        scoreType = AT_MOST
    elif best >= searchBeta:
        scoreType = AT_LEAST
    else:
        scoreType = EXACT
    if len(transpositionTable) > MAX_TABLE_SIZE:
        transpositionTable.clear()
    transpositionTable[key] = (depth, scoreType, best, bestMove)
    return best

def minimax(board, depth, maximising, player, deadline, alpha, beta):
    if time.perf_counter() > deadline:
        raise OutOfTime

    # Have we already searched this exact position at least this deep?
    key = None
    rememberedMove = None
    if depth > 0:
        key = positionKey(board, player)
        remembered = transpositionTable.get(key)
        if remembered is not None:
            storedDepth, scoreType, storedScore, rememberedMove = remembered
            if storedDepth >= depth:
                if scoreType == EXACT:
                    return storedScore
                elif scoreType == AT_LEAST:
                    alpha = max(alpha, storedScore)
                else:
                    beta = min(beta, storedScore)
                if beta <= alpha:
                    return storedScore
    searchAlpha, searchBeta = alpha, beta

    side = board.sideToMove
    moves = legalMoves(board)
    if not moves:
        if side == player:
            return -10000 - depth      # losing sooner (more depth still left) is worse
        else:
            return 10000 + depth       # winning sooner is better
    elif depth == 0:
        return evaluate(board, player)
    else:
        moves.sort(key=lambda move: moveScore(board, move), reverse=True)
        if rememberedMove in moves:    # the best move found here last time is tried first
            moves.remove(rememberedMove)
            moves.insert(0, rememberedMove)
        bestMove = None
        if maximising:
            best = -float("inf")
            for move in moves:
                sim = simulate(board, move)
                score = minimax(sim, depth - 1, not maximising, player, deadline, alpha, beta)
                if score > best:
                    bestMove = move
                best = max(best, score)
                alpha = max(alpha, best)
                if beta <= alpha:
                    break
            return rememberResult(key, depth, best, bestMove, searchAlpha, searchBeta)
        else:
            best = float("inf")
            for move in moves:
                sim = simulate(board, move)
                score = minimax(sim, depth - 1, not maximising, player, deadline, alpha, beta)
                if score < best:
                    bestMove = move
                best = min(best, score)
                beta = min(beta, best)
                if beta <= alpha:
                    break
            return rememberResult(key, depth, best, bestMove, searchAlpha, searchBeta)

gameClock = {"start": None, "lastPly": 0}


def thinkingTime(budget, ply):
    now = time.perf_counter()
    if gameClock["start"] is None or ply <= gameClock["lastPly"]:
        gameClock["start"] = now
    gameClock["lastPly"] = ply

    secondsLeft = 300 - 25 - (now - gameClock["start"])
    seconds = min(budget * 0.72, 10.0)
    if ply > 40:
        seconds = min(seconds, 3.0)
    seconds = min(seconds, secondsLeft / 12)
    return min(max(seconds, 0.5), budget * 0.72)


def bestCapture(legal, board):
    # Emergency fallback: the most valuable capture, otherwise the first legal move.
    bestValue, bestPair = 0, legal[0]
    for piece, move in legal:
        for position in move.captures:
            victim = board[position].piece
            if victim is not None and values.get(victim.name.lower(), 0) > bestValue:
                bestValue, bestPair = values.get(victim.name.lower(), 0), (piece, move)
    return bestPair


def agent(board, player, var):
    deadline = time.perf_counter() + thinkingTime(var[1], var[0])
    legal = list_legal_moves_for(board, player)
    if not legal:
        return None, None
    random.shuffle(legal)
    bestPair = legal[0]

    try:
        transpositionTable.clear()     # positions from the last move are not reused
        fastBoard = toFastBoard(board)
        agentSide = WHITE if player.name == "white" else BLACK

        fastMoveFor = {(move[0], move[1]): move for move in legalMoves(fastBoard)}
        candidates = []
        for piece, move in legal:
            key = (squareIndex(piece.position.x, piece.position.y), squareIndex(move.position.x, move.position.y))
            if key in fastMoveFor:
                candidates.append((fastMoveFor[key], piece, move))
        if not candidates:
            return bestCapture(legal, board)
        candidates.sort(key=lambda candidate: moveScore(fastBoard, candidate[0]), reverse=True)
        bestPair = (candidates[0][1], candidates[0][2])

        depth = 1
        while True:
            depthBestScore = -float("inf")
            depthBestCandidate = None
            alpha = -float("inf")
            beta = float("inf")
            for candidate in candidates:
                sim = simulate(fastBoard, candidate[0])
                score = minimax(sim, depth - 1, False, agentSide, deadline, alpha, beta)
                if score > depthBestScore:
                    depthBestScore = score
                    depthBestCandidate = candidate
                alpha = max(alpha, depthBestScore)
            bestPair = (depthBestCandidate[1], depthBestCandidate[2])
            candidates.remove(depthBestCandidate)
            candidates.insert(0, depthBestCandidate)
            if depthBestScore >= 10000 or depth >= 30:
                break
            depth += 1
    except Exception:        # out of time, or anything unexpected: play the best move found so far
        pass
    return bestPair
