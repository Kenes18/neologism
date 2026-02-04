document.addEventListener("DOMContentLoaded", () => {
  const box = document.getElementById("quiz-box");
  const questions = JSON.parse(box.dataset.questions || "[]");
  const qWord = document.getElementById("q-word");
  const optionsDiv = document.getElementById("options");
  const feedback = document.getElementById("feedback");
  const nextBtn = document.getElementById("next-btn");
  const progressText = document.getElementById("progress-text");
  const progressFill = document.getElementById("progress-fill");

  let index = 0;
  let score = 0;
  let answered = false;

  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(";").shift();
  }

  async function checkAnswer(btn, wordId, selected) {
    if (answered) return;
    answered = true;

    const buttons = document.querySelectorAll(".quiz-opt");
    buttons.forEach((b) => (b.disabled = true));

    const res = await fetch("/quiz/check/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCookie("csrftoken"),
      },
      body: JSON.stringify({ word_id: wordId, selected }),
    });

    const data = await res.json();

    if (data.correct) {
      btn.classList.add("correct");
      feedback.textContent = "✅ Дұрыс!";
      feedback.style.color = "var(--success)";
      score++;
    } else {
   
      btn.classList.add("wrong");
      buttons.forEach((b) => {
        if (b.textContent.trim() === (data.correct_answer || "").trim()) {
          b.classList.add("correct");
        }
      });
      feedback.textContent = "❌ Қате жауап.";
      feedback.style.color = "#ff7070";
    }
  }


  function showQuestion() {
    feedback.textContent = "";
    answered = false;
    const q = questions[index];
    qWord.textContent = `Сөз: ${q.word}`;
    optionsDiv.innerHTML = "";
    q.options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.textContent = opt;
      btn.className = "quiz-opt";
      btn.onclick = () => checkAnswer(btn, q.id, opt);
      optionsDiv.appendChild(btn);
    });
    updateProgress();
  }

  function updateProgress() {
    progressText.textContent = `${index + 1} / ${questions.length}`;
    progressFill.style.width = `${((index + 1) / questions.length) * 100}%`;
  }

  nextBtn.addEventListener("click", () => {
    if (index < questions.length - 1) {
      index++;
      showQuestion();
    } else {
      finishQuiz();
    }
  });

  function finishQuiz() {
    qWord.textContent = "🎉 Квиз аяқталды!";
    optionsDiv.innerHTML = "";
    feedback.textContent = `Сіздің нәтижеңіз: ${score} / ${questions.length}`;
    feedback.style.color = "var(--primary)";
    nextBtn.style.display = "none";
    progressFill.style.width = "100%";
  }

  showQuestion();
});
