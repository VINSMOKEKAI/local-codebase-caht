// -------------------------------
// Switch Statement Demonstration
// -------------------------------

// ======================================================
// 1. BASIC SYNTAX & STRICT EQUALITY
// ======================================================

console.log("--- 1. BASIC SYNTAX & STRICT EQUALITY ---");

// Expression is the STRING "1"
switch ("1") {
  case 1:
    // "1" === 1 → false (no match due to type mismatch)
    console.log("Case 1 matched (Number)");
    break;

  case "1":
    // "1" === "1" → true (this case matches)
    console.log("Case 1 matched (String)");
    break;

  default:
    console.log("Default executed");
}
// → "Case 1 matched (String)"

// ======================================================
// 2. RANDOM NUMBER EXAMPLE
// ======================================================

// Generate a random number between 1–5
const randomNum = Math.floor(Math.random() * 5 + 1);

console.log("\n--- 2. RANDOM NUMBER EXAMPLE ---");
console.log("Random number:", randomNum);

switch (randomNum) {
  case 1:
    console.log("You got 1");
    break;
  case 2:
    console.log("You got 2");
    break;
  case 3:
    console.log("You got 3");
    break;
  case 4:
    console.log("You got 4");
    break;
  case 5:
    console.log("You got 5");
    break;
  default:
    console.log("Unexpected value");
}
// Each case stops with `break` — preventing fall-through.

// ======================================================
// 3. GROUPING CASES (FALL-THROUGH LOGIC)
// ======================================================

console.log("\n--- 3. GROUPING CASES (FALL-THROUGH) ---");

let dayIndex = 6; // Example: 6 = Saturday
let dayType;

switch (dayIndex) {
  case 1:
  case 2:
  case 3:
  case 4:
  case 5:
    // Falls through all these cases until it hits shared logic
    dayType = "Weekday";
    break;

  case 6:
  case 0:
    // 6 = Saturday, 0 = Sunday
    dayType = "Weekend";
    break;

  default:
    dayType = "Invalid Day Index";
}

console.log(`Day ${dayIndex} is a: ${dayType}`);
// → "Day 6 is a: Weekend"

// ======================================================
// 4. SWITCH WITH RANGE CHECKS (Switching on 'true')
// ======================================================

console.log("\n--- 4. SWITCH with RANGE CHECKS ---");

let score = 85;
let grade;

switch (true) {
  case score >= 90:
    grade = "A";
    break;
  case score >= 80:
    grade = "B"; // First matching case
    break;
  case score >= 70:
    grade = "C";
    break;
  default:
    grade = "F";
}

console.log(`Score ${score} is grade: ${grade}`);
// → "Score 85 is grade: B"

// ======================================================
// 5. ROCK, PAPER, SCISSORS (IF/ELSE ALTERNATIVE)
// ======================================================

console.log("\n--- 5. ROCK, PAPER, SCISSORS (If/Else Alternative) ---");

let playerChoice = "rock";
let computerChoice = "paper";
let result;

if (playerChoice === computerChoice) {
  result = "It's a tie!";
} else if (
  (playerChoice === "rock" && computerChoice === "scissors") ||
  (playerChoice === "paper" && computerChoice === "rock") ||
  (playerChoice === "scissors" && computerChoice === "paper")
) {
  result = "Player wins!";
} else {
  result = "Computer wins!";
}

console.log(`Player: ${playerChoice}, Computer: ${computerChoice} → ${result}`);
// → "Player: rock, Computer: paper → Computer wins!"
