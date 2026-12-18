/* Progress component. Remembers finished lessons in this browser (localStorage).
 *
 * In a lesson, put this in the footer; the id is the lesson's four-digit number:
 *   <button class="mark-done" data-lesson="0007">Mark this lesson done</button>
 *
 * On the course home (index.html), give each row the same id:
 *   <li data-lesson="0007">...</li>
 * Finished rows get the class "done". An element with id="progress-count",
 * if present, shows "N of M lessons done".
 */
(() => {
  const KEY = "ai-engineer-done";
  let done = [];
  try { done = JSON.parse(localStorage.getItem(KEY) || "[]"); } catch (e) { done = []; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(done)); } catch (e) {} };

  document.querySelectorAll("button.mark-done").forEach((button) => {
    const id = button.dataset.lesson;
    const paint = () => {
      const isDone = done.includes(id);
      button.classList.toggle("done", isDone);
      button.textContent = isDone ? "Done ✓ (click to undo)" : "Mark this lesson done";
    };
    button.addEventListener("click", () => {
      done = done.includes(id) ? done.filter((x) => x !== id) : [...done, id];
      save();
      paint();
    });
    paint();
  });

  const rows = [...document.querySelectorAll("li[data-lesson]")];
  rows.forEach((row) => row.classList.toggle("done", done.includes(row.dataset.lesson)));
  const count = document.getElementById("progress-count");
  if (count && rows.length) {
    const n = rows.filter((row) => done.includes(row.dataset.lesson)).length;
    count.textContent = `${n} of ${rows.length} lessons done`;
  }
})();
