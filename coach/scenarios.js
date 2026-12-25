// The prompt cards. The game and the glasses preview both read this file,
// so a child sees the same words in both places.
// Everything after the "=" must stay valid JSON (double quotes, no comments).
//
// Rule: a card may ask or say "stop" or "wait". No card may tell a child to go,
// or that it is safe. A test checks this (tests/test_glasses.py).
const SCENARIOS = {
  "crossing": {
    "title": "Cross the street",
    "about": "Stop, check the signal, look for cars, check with your grown-up.",
    "cards": [
      {"id": "stop", "picture": "feet", "question": "Are your feet behind the curb?", "instruction": "Stop at the curb.", "tile": "Stop"},
      {"id": "signal", "picture": "hand", "question": "Is the hand red?", "instruction": "Look at the signal.", "tile": "Signal"},
      {"id": "left", "picture": "left", "question": "Look left. Is a car moving?", "instruction": "Look left.", "tile": "Left"},
      {"id": "right", "picture": "right", "question": "Look right. Is a car moving?", "instruction": "Look right.", "tile": "Right"},
      {"id": "turning", "picture": "turn", "question": "Is a car or bike turning toward you?", "instruction": "Look for turning cars and bikes.", "tile": "Turning"},
      {"id": "grownup", "picture": "together", "question": "What does your grown-up say?", "instruction": "Check with your grown-up.", "tile": "Grown-up"}
    ]
  },
  "noise": {
    "title": "A sudden loud noise",
    "about": "Notice it, work out what it is, pick something that helps.",
    "cards": [
      {"id": "notice", "picture": "ear", "question": "Do you hear something loud?", "instruction": "Stop. Something is loud.", "tile": "Notice"},
      {"id": "what", "picture": "look", "question": "What is making the noise?", "instruction": "Find the noise.", "tile": "Find it"},
      {"id": "far", "picture": "far", "question": "Is it on the sidewalk with you?", "instruction": "See where it is.", "tile": "Where?"},
      {"id": "help", "picture": "breath", "question": "What would help you?", "instruction": "Pick something that helps.", "tile": "Help"},
      {"id": "ready", "picture": "together", "question": "Do you feel ready?", "instruction": "Tell your grown-up how you feel.", "tile": "Ready?"}
    ]
  },
  "line": {
    "title": "Wait in line at the bodega",
    "about": "Find the end of the line, wait, take your turn.",
    "cards": [
      {"id": "end", "picture": "line", "question": "Where is the end of the line?", "instruction": "Find the end of the line.", "tile": "End of line"},
      {"id": "front", "picture": "person", "question": "Is someone in front of you?", "instruction": "Wait behind the person.", "tile": "Wait"},
      {"id": "turn", "picture": "snack", "question": "Is it your turn?", "instruction": "Put your snack on the counter.", "tile": "My turn"},
      {"id": "thanks", "picture": "talk", "question": "How do you want to say thank you?", "instruction": "Say thank you your way.", "tile": "Thank you"}
    ]
  }
};
