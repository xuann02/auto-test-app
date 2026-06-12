// randomChoice.js
// let x = Math.floor(Math.random() * 2)

// console.log("Random: ", + x )

// output.choice = x

// // randomChoice.js
// var x = Math.floor(Math.random() * 2);

// // Tạo các biến logic trực tiếp
// output.isZero = x === 0;
// output.isOne = x === 1;

// print("JS Log - Choice: " + x);

var x = Math.floor(Math.random() * 2);
// Nếu x = 0 thì bấm "I don't know", nếu x = 1 thì bấm "Next"
output.targetText = (x === 0) ? "I don't know" : "Next";