function botMove() {
  let bestScore = -Infinity;
  let bestMove;

  for (let i = 0; i < board.length; i++) {
    if (board[i] === "") {
      board[i] = "O";

      const score = minimax(board, 0, false);

      board[i] = "";
      if (score > bestScore) {
        bestScore = score;
        bestMove = i;
      }
    }
  }

  const cell = document.getElementById(`cell${bestMove}`);
  cell.textContent = currentPlayer;
  cell.setAttribute("data-value", currentPlayer);
  board[bestMove] = currentPlayer;

  if (checkWinner(currentPlayer)) {
    document.getElementById("message").textContent = `Игрок ${currentPlayer} победил!`;
    gameEnded = true;
  } else if (isBoardFull()) {
    document.getElementById("message").textContent = "Ничья!";
    gameEnded = true;
    currentPlayer = currentPlayer === "X" ? "O" : "X";
  } else {
    currentPlayer = currentPlayer === "X" ? "O" : "X";
  }
}

function minimax(board, depth, isMaximizing) {
  if (checkWinner("X")) {
    return -10;
  }
  if (checkWinner("O")) {
    return 10;
  }
  if (isBoardFull()) {
    return 0;
  }

  if (isMaximizing) {
    let bestScore = -Infinity;
    for (let i = 0; i < board.length; i++) {
      if (board[i] === "") {
        board[i] = "O";
        const score = minimax(board, depth + 1, false);
        board[i] = "";
        bestScore = Math.max(score, bestScore);
      }
    }
    return bestScore;
  }

  let bestScore = Infinity;
  for (let i = 0; i < board.length; i++) {
    if (board[i] === "") {
      board[i] = "X";
      const score = minimax(board, depth + 1, true);
      board[i] = "";
      bestScore = Math.min(score, bestScore);
    }
  }
  return bestScore;
}
