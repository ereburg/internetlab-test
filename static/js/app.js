const form = document.getElementById("contactForm");
const submitBtn = document.getElementById("submitBtn");
const apiError = document.getElementById("apiError");
const resultDiv = document.getElementById("result");

const labels = {
  sentiment: { positive: "Положительная", neutral: "Нейтральная", negative: "Негативная" },
  category: { bug: "Баг", feature: "Предложение", question: "Вопрос", complaint: "Жалоба", other: "Другое" },
};

function clearErrors() {
  document.querySelectorAll(".error").forEach(el => el.textContent = "");
  apiError.style.display = "none";
}

function showFieldError(id, msg) {
  document.getElementById(id).textContent = msg;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  resultDiv.style.display = "none";

  const name = document.getElementById("name").value.trim();
  const email = document.getElementById("email").value.trim();
  const phone = document.getElementById("phone").value.trim();
  const comment = document.getElementById("comment").value.trim();

  let valid = true;
  if (name.length < 2) { showFieldError("nameError", "Минимум 2 символа"); valid = false; }
  if (!email.includes("@")) { showFieldError("emailError", "Некорректный email"); valid = false; }
  if (phone.length < 7) { showFieldError("phoneError", "Некорректный номер"); valid = false; }
  if (comment.length < 10) { showFieldError("commentError", "Минимум 10 символов"); valid = false; }
  if (!valid) return;

  submitBtn.disabled = true;
  submitBtn.innerHTML = '<span class="spinner"></span> Отправка...';

  try {
    const res = await fetch("/api/contact", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, phone, comment }),
    });

    const data = await res.json();

    if (!res.ok) {
      apiError.textContent = data.error || "Что-то пошло не так";
      apiError.style.display = "block";
      return;
    }

    const r = data.data;
    resultDiv.style.display = "block";
    resultDiv.innerHTML = `
      <div class="result-item">
        <strong>Тональность:</strong>
        <span class="badge badge-${r.sentiment}">${labels.sentiment[r.sentiment] || r.sentiment}</span>
      </div>
      <div class="result-item">
        <strong>Категория:</strong>
        <span class="badge badge-${r.category}">${labels.category[r.category] || r.category}</span>
      </div>
      <div class="result-item" style="flex-direction:column;align-items:flex-start">
        <strong>Ответ:</strong>
        <p style="margin-top:0.25rem">${r.reply}</p>
      </div>
    `;

    form.reset();
  } catch (err) {
    apiError.textContent = "Ошибка сети. Попробуйте снова.";
    apiError.style.display = "block";
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Отправить";
  }
});
