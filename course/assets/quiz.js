/* Quiz component. Markup:
 *
 *   <div class="quiz">
 *     <div class="q" data-answer="2">        <!-- zero-based index of the right button -->
 *       <p>Question?</p>
 *       <button>A</button><button>B</button><button>C</button>
 *       <p class="explain">Shown after answering.</p>
 *     </div>
 *     <p class="score"></p>                  <!-- optional running score -->
 *   </div>
 *
 * The first click on a question is the one that counts towards the score.
 */
document.querySelectorAll(".quiz").forEach((quiz) => {
  const questions = [...quiz.querySelectorAll(".q")];
  const score = quiz.querySelector(".score");
  let correct = 0;
  let answered = 0;

  questions.forEach((q) => {
    const buttons = [...q.querySelectorAll("button")];
    const answer = Number(q.dataset.answer);
    buttons.forEach((button, i) => {
      button.addEventListener("click", () => {
        if (q.classList.contains("done")) return;
        q.classList.add("done");
        answered += 1;
        if (i === answer) correct += 1;
        else button.classList.add("wrong");
        buttons[answer].classList.add("right");
        buttons.forEach((b) => (b.disabled = true));
        if (score) {
          score.textContent =
            answered === questions.length
              ? `Score: ${correct} of ${questions.length}`
              : `${answered} of ${questions.length} answered`;
        }
      });
    });
  });
});
