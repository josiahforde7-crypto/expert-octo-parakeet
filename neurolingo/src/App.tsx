import React, { useMemo, useState } from "react";

/**
 * Evidence-based language learning MVP
 *
 * Principles used:
 * 1. Retrieval practice: user attempts answer before seeing it
 * 2. Spaced repetition: next review interval grows with success
 * 3. Interleaving: different card types are mixed
 * 4. Desirable difficulty: confidence grading adjusts interval
 */

type CardType = "vocab" | "sentence" | "listening" | "grammar";

type Card = {
  id: string;
  prompt: string;
  answer: string;
  type: CardType;
  hint?: string;
  audioUrl?: string;
  ease: number; // how easy this card is for the learner
  interval: number; // days until next review
  repetitions: number;
  dueDate: string; // ISO date
  lastReviewed?: string;
};

type Grade = 0 | 1 | 2 | 3 | 4 | 5;
// 0-2 = failed or struggled
// 3 = hard recall
// 4 = good recall
// 5 = easy recall

const todayISO = () => new Date().toISOString();

const addDays = (days: number) => {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString();
};

// Starter content
const starterDeck: Card[] = [
  {
    id: "1",
    prompt: "Translate to Spanish: apple",
    answer: "manzana",
    type: "vocab",
    hint: "A common fruit",
    ease: 2.5,
    interval: 0,
    repetitions: 0,
    dueDate: todayISO(),
  },
  {
    id: "2",
    prompt: "Translate: I am tired",
    answer: "Estoy cansado / Estoy cansada",
    type: "sentence",
    hint: "Use estar, not ser",
    ease: 2.5,
    interval: 0,
    repetitions: 0,
    dueDate: todayISO(),
  },
  {
    id: "3",
    prompt: "Choose the correct article for 'agua' in Spanish",
    answer: "el agua",
    type: "grammar",
    hint: "Feminine noun, but special singular article rule",
    ease: 2.5,
    interval: 0,
    repetitions: 0,
    dueDate: todayISO(),
  },
  {
    id: "4",
    prompt: "Translate to Spanish: Where is the train station?",
    answer: "¿Dónde está la estación de tren?",
    type: "sentence",
    hint: "Travel phrase",
    ease: 2.5,
    interval: 0,
    repetitions: 0,
    dueDate: todayISO(),
  },
  {
    id: "5",
    prompt: "Translate to Spanish: to eat",
    answer: "comer",
    type: "vocab",
    hint: "Infinitive verb",
    ease: 2.5,
    interval: 0,
    repetitions: 0,
    dueDate: todayISO(),
  },
];

function shuffle<T>(arr: T[]): T[] {
  const copy = [...arr];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

/**
 * SM-2 inspired scheduler
 * This is a simplified scheduling model:
 * - low grades reset progress
 * - higher grades increase interval
 * - ease factor changes based on performance
 */
function updateCard(card: Card, grade: Grade): Card {
  let ease = card.ease;
  let repetitions = card.repetitions;
  let interval = card.interval;

  if (grade < 3) {
    repetitions = 0;
    interval = 1;
  } else {
    repetitions += 1;

    if (repetitions === 1) {
      interval = 1;
    } else if (repetitions === 2) {
      interval = 3;
    } else {
      interval = Math.round(interval * ease);
    }
  }

  ease = Math.max(
    1.3,
    ease + (0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02))
  );

  return {
    ...card,
    ease,
    repetitions,
    interval,
    lastReviewed: todayISO(),
    dueDate: addDays(interval),
  };
}

/**
 * Interleave by attempting not to repeat the same type back-to-back.
 */
function buildSession(cards: Card[], sessionSize = 10): Card[] {
  const dueCards = cards.filter((c) => new Date(c.dueDate) <= new Date());

  if (dueCards.length === 0) return [];

  const byType: Record<CardType, Card[]> = {
    vocab: [],
    sentence: [],
    listening: [],
    grammar: [],
  };

  for (const card of shuffle(dueCards)) {
    byType[card.type].push(card);
  }

  const types: CardType[] = ["vocab", "sentence", "grammar", "listening"];
  const result: Card[] = [];
  let lastType: CardType | null = null;

  while (result.length < sessionSize) {
    let picked = false;

    for (const type of shuffle(types)) {
      if (type !== lastType && byType[type].length > 0) {
        const next = byType[type].shift();
        if (next) {
          result.push(next);
          lastType = type;
          picked = true;
          break;
        }
      }
    }

    if (!picked) {
      const fallbackType = types.find((t) => byType[t].length > 0);
      if (!fallbackType) break;
      const next = byType[fallbackType].shift();
      if (next) {
        result.push(next);
        lastType = fallbackType;
      }
    }
  }

  return result;
}

export default function App() {
  const [deck, setDeck] = useState<Card[]>(starterDeck);
  const [sessionIndex, setSessionIndex] = useState(0);
  const [showAnswer, setShowAnswer] = useState(false);
  const [typedAnswer, setTypedAnswer] = useState("");
  const [studyStarted, setStudyStarted] = useState(false);

  const session = useMemo(() => buildSession(deck, 10), [deck]);
  const currentCard = session[sessionIndex];

  const normalize = (s: string) =>
    s.toLowerCase().trim().replace(/[¿?¡!.,]/g, "");

  const isCloseMatch = (userInput: string, correctAnswer: string) => {
    const user = normalize(userInput);
    const accepted = correctAnswer.split("/").map((a) => normalize(a));
    return accepted.includes(user);
  };

  const handleGrade = (grade: Grade) => {
    if (!currentCard) return;

    const updated = updateCard(currentCard, grade);
    setDeck((prev) => prev.map((c) => (c.id === updated.id ? updated : c)));

    setTypedAnswer("");
    setShowAnswer(false);
    setSessionIndex((prev) => prev + 1);
  };

  const handleSelfCheck = () => {
    if (!currentCard) return;
    setShowAnswer(true);
  };

  const autoSuggestGrade = (): Grade | null => {
    if (!currentCard || !typedAnswer.trim()) return null;
    return isCloseMatch(typedAnswer, currentCard.answer) ? 4 : 2;
  };

  if (!studyStarted) {
    return (
      <div style={styles.page}>
        <div style={styles.card}>
          <h1>NeuroLingo</h1>
          <p>
            Learn with retrieval practice, spacing, and interleaving.
          </p>
          <p>Cards due today: {session.length}</p>
          <button style={styles.button} onClick={() => setStudyStarted(true)}>
            Start Study Session
          </button>
        </div>
      </div>
    );
  }

  if (!currentCard) {
    const dueTomorrow = deck.filter(
      (c) => new Date(c.dueDate) > new Date()
    ).length;

    return (
      <div style={styles.page}>
        <div style={styles.card}>
          <h2>Session complete</h2>
          <p>You finished all due cards for now.</p>
          <p>Scheduled for future review: {dueTomorrow}</p>
          <button
            style={styles.button}
            onClick={() => {
              setStudyStarted(false);
              setSessionIndex(0);
            }}
          >
            Back Home
          </button>
        </div>
      </div>
    );
  }

  const suggestedGrade = autoSuggestGrade();

  return (
    <div style={styles.page}>
      <div style={styles.card}>
        <div style={styles.badges}>
          <span style={styles.badge}>Type: {currentCard.type}</span>
          <span style={styles.badge}>Card {sessionIndex + 1} / {session.length}</span>
        </div>

        <h2>{currentCard.prompt}</h2>

        {currentCard.hint && !showAnswer && (
          <p style={styles.hint}>Hint: {currentCard.hint}</p>
        )}

        <textarea
          style={styles.textarea}
          placeholder="Type your answer from memory before revealing it..."
          value={typedAnswer}
          onChange={(e) => setTypedAnswer(e.target.value)}
        />

        {!showAnswer ? (
          <button style={styles.button} onClick={handleSelfCheck}>
            Reveal Answer
          </button>
        ) : (
          <>
            <div style={styles.answerBox}>
              <strong>Correct answer:</strong>
              <p>{currentCard.answer}</p>
            </div>

            {typedAnswer.trim() && (
              <p>
                System check:{" "}
                <strong>
                  {suggestedGrade && suggestedGrade >= 4 ? "Close match" : "Needs review"}
                </strong>
              </p>
            )}

            <p>How well did you recall it?</p>

            <div style={styles.gradeRow}>
              <button style={styles.smallButton} onClick={() => handleGrade(1)}>
                Again
              </button>
              <button style={styles.smallButton} onClick={() => handleGrade(3)}>
                Hard
              </button>
              <button style={styles.smallButton} onClick={() => handleGrade(4)}>
                Good
              </button>
              <button style={styles.smallButton} onClick={() => handleGrade(5)}>
                Easy
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: {
    minHeight: "100vh",
    display: "flex",
    justifyContent: "center",
    alignItems: "center",
    background: "#f4f6f8",
    padding: 24,
    fontFamily: "Arial, sans-serif",
  },
  card: {
    width: "100%",
    maxWidth: 680,
    background: "#fff",
    borderRadius: 18,
    padding: 24,
    boxShadow: "0 10px 30px rgba(0,0,0,0.08)",
  },
  badges: {
    display: "flex",
    gap: 8,
    marginBottom: 16,
    flexWrap: "wrap",
  },
  badge: {
    background: "#eef2ff",
    padding: "6px 10px",
    borderRadius: 999,
    fontSize: 12,
  },
  hint: {
    color: "#555",
    fontStyle: "italic",
  },
  textarea: {
    width: "100%",
    minHeight: 120,
    padding: 12,
    borderRadius: 10,
    border: "1px solid #ccc",
    marginTop: 12,
    marginBottom: 16,
    fontSize: 16,
  },
  button: {
    padding: "12px 18px",
    border: "none",
    borderRadius: 10,
    cursor: "pointer",
    fontSize: 16,
  },
  smallButton: {
    padding: "10px 14px",
    border: "none",
    borderRadius: 10,
    cursor: "pointer",
    fontSize: 14,
  },
  answerBox: {
    marginTop: 16,
    marginBottom: 16,
    padding: 14,
    borderRadius: 10,
    background: "#f8fafc",
    border: "1px solid #e2e8f0",
  },
  gradeRow: {
    display: "flex",
    gap: 10,
    flexWrap: "wrap",
    marginTop: 12,
  },
};
