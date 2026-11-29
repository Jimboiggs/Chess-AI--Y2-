# Chess AI (Python)
## Description
The aim of this project it to make the best possible AI agent to defeat another agent at a modified game of chess. I started with the given random agent to see what functions were given and how to interface with the given game files. I then made the following agents in this order:
* Greedy agent - Simply prioritises taking opponent's pieces
* Minimax agent - Simulates possible moves and maximises agent's turn and minimises opponent's turn
* Iterative deepening agent - Runs minimax as deep as possible within the time limit
* Alpha-beta pruning agent - Doesn't keep searching when there isn't going to be a better solution
* Move ordering agent - Scores moves and explores higher scoring moves first
* Faster board agent - uses its own functions for the board since ChessMaker can be slow
* Transposition tables agent - Stores previously calculated game positions

I tested the agents frequently on my local machine and weekly on the server to ensure I accounted for different searching speeds.

## Usage
All of the agents are stored in the 'possible-agents' folder. The current best agent is stored in the agent.py file. To run the agent you can use the following command in powershell:

```python test_fullgame.py```

Requires Chessmaker installed:

```pip install chessmaker```

## Modified chess explanation
The board consists of several pieces chosen from the set {Right, Knight, Bishop, Queen, King,
Pawn}, each with its own movement rules:
* Right: Moves any number of squares horizontally or vertically. They can also move in an
L-shape: two squares in one direction, then one square perpendicular. It can jump over
other pieces.
* Knight: Moves in an L-shape: two squares in one direction, then one square
perpendicular, jumping over other pieces.
* Bishop: Moves any number of squares diagonally.
* King: Moves one square in any direction.
* Queen: Moves any number of squares diagonally, horizontally, or vertically.
* Pawn: Move one square forward. Pawn captures an opponent piece by moving one
square diagonally forward to the occupied square. When pawn can reach the
opponent's back rank, pawn is promoted to Queen.

## Generative AI usage
The coursework rules stated generative AI was allowed to assist development. Therefore, I made the main search algorithms and evaluation functions myself. I later used Claude to help optimise the agent with a faster board, improved evaluation function and transposition tables. I found this balance helped me properly understand how the search algorithms worked whilst still developing a competitive agent.
