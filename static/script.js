const chatsContainer = document.querySelector(".chats-container")
const Container = document.querySelector(".chat-container")
const promptForm = document.querySelector(".prompt-form");
const promptInput = promptForm ? promptForm.querySelector(".prompt-input") : null;
const fileInput = promptForm ? promptForm.querySelector("#file-input") : null;
const fileUploadWrapper = promptForm ? promptForm.querySelector(".file-upload-wrapper") : null;

// This file wires chat UI to Flask RAG endpoints (/api/chat_rag and /api/upload_pdf)

let userMessage = "";
const chatHistory = [];

// Function to create message elements
const createMsgElement = (content, ...classes) => {
  const div = document.createElement("div");
  div.classList.add("message", ...classes);
  div.innerHTML =content;
  return div;
}

// Scroll to the bottom of the container
const scrollToBottom = () => Container.scrollTo({ top: Container.scrollHeight, behavior: "smooth"});

// Simulate typing effect for bot response. Accepts optional done callback.
const typingEffect = (text, textElement, botMsgDiv, doneCallback = null) => {
  textElement.textContent = "";
  const words = text.split(" ");
  let wordIndex = 0;

  // Set an interval to type each word
  const typingInterval = setInterval(() => {
    if (wordIndex < words.length) {
      textElement.textContent += (wordIndex === 0 ? "" : " ") + words[wordIndex++];
      botMsgDiv.classList.remove("loading");
      scrollToBottom();
    } else {
      botMsgDiv.classList.remove("loading");
      clearInterval(typingInterval);
      if (typeof doneCallback === 'function') {
        try { doneCallback(); } catch (e) { console.error('typingEffect callback error', e); }
      }
    }
  }, 40);
}

// Update character counter
const updateCharCounter = () => {
  const charCounter = document.getElementById('charCounter');
  if (!charCounter) return;

  const input = document.getElementById('chatInput');
  const current = input.value.length;
  const max = input.getAttribute('maxlength');
  const currentSpan = charCounter.querySelector('.current');
  
  currentSpan.textContent = current;
  charCounter.classList.toggle('near-limit', current > max * 0.9);
  charCounter.classList.toggle('at-limit', current === max);
};

// Make the API call bot response
const generateResponse = async (botMsgDiv) => {
  const textElement = botMsgDiv.querySelector(".message-text");
  const sendBtn = document.getElementById('sendBtn');
  
  if (!userMessage || userMessage.length > 2000) {
    return;
  }
  
  // Show sending animation
  sendBtn.classList.add('sending');

  // Add user message to the chat history
  chatHistory.push({
    role: "user",
    parts: [{ text: userMessage}]
  });

    try {
      // Call RAG chat endpoint with the user's latest message
      const resp = await fetch('/api/chat_rag', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: userMessage,
          conversation_id: this.currentConversationId
        })
      });
      const j = await resp.json();
      const responseText = resp.ok ? (j.answer || 'No answer') : (j.error || 'Error from server');
      // When typing completes, append contexts (if any)
      const appendContexts = () => {
        try {
          if (j && Array.isArray(j.contexts) && j.contexts.length > 0) {
            const ctxWrap = document.createElement('div');
            ctxWrap.classList.add('rag-contexts');
            ctxWrap.style.marginTop = '8px';
            ctxWrap.style.fontSize = '12px';
            ctxWrap.style.color = '#444';
            let html = '<strong>Sources:</strong><ul style="margin:6px 0 0 14px;">';
            j.contexts.slice(0,5).forEach(c => {
              const src = (c.meta && c.meta.source) ? c.meta.source : (c.id || 'doc');
              const excerpt = (c.text || '').slice(0, 180).replace(/\n/g, ' ');
              html += `<li><em>${src}</em>: ${excerpt}${(c.text && c.text.length>180)?'...':''}</li>`;
            });
            html += '</ul>';
            ctxWrap.innerHTML = html;
            botMsgDiv.appendChild(ctxWrap);
            scrollToBottom();
          }
        } catch (e) {
          console.error('Failed to render contexts', e);
        }
      };

      typingEffect(responseText, textElement, botMsgDiv, appendContexts);
      chatHistory.push({ role: 'model', parts: [{ text: responseText }] });
    } catch (error) {
      console.error(error);
      textElement.textContent = 'Failed to contact RAG service';
      chatHistory.push({ role: 'model', parts: [{ text: 'Failed to contact RAG service' }] });
    }
}

// handle the form submission
const handleFormSubmit = (e) => {
  e.preventDefault();
  const input = document.getElementById('chatInput');
  userMessage = input.value.trim();
  const charCount = userMessage.length;

  // Validate message length
  if (!userMessage || charCount > 2000) {
      return;
  }

  // Show sending animation
  const sendBtn = document.getElementById('sendBtn');
  if (sendBtn) {
      sendBtn.classList.add('sending');
  }

  promptInput.value = "";

  // Generate user message HTML and add in the chat container
  const userMsgHTML = '<p class="message-text"></p>';
  const userMsgDiv = createMsgElement(userMsgHTML, "user-message");

  userMsgDiv.querySelector(".message-text").textContent = userMessage;
  chatsContainer.appendChild(userMsgDiv);
  scrollToBottom();

  setTimeout(() => {
    //Generate bot message HTML and in the chats container in 600ms
    const botMsgHTML = '<i class="fas fa-robot"></i><p class="message-text">Just a sec..</p>';
    const botMsgDiv = createMsgElement(botMsgHTML, "bot-message", "loading");
    chatsContainer.appendChild(botMsgDiv);
    scrollToBottom();
    generateResponse(botMsgDiv);
  }, 600);

}

// Handle file input change (File upload)
if (fileInput) {
  fileInput.addEventListener('change', () => {
    const file = fileInput.files[0];
    if (!file) return;

    const isImage = file.type.startsWith('image/');
    const reader = new FileReader();
    reader.readAsDataURL(file);

    reader.onload = (e) => {
      if (fileUploadWrapper) {
        const preview = fileUploadWrapper.querySelector('.file-previw');
        if (preview) preview.src = e.target.result;
        fileUploadWrapper.classList.add('active', isImage ? 'img-attached' : 'file-attached');
      }
      fileInput.value = '';
    }
  });
}

// Inject simple PDF uploader near the prompt form if not present
function ensurePdfUploader() {
  if (!promptForm) return;
  if (document.getElementById('pdf-upload')) return;
  const wrapper = document.createElement('div');
  wrapper.style.margin = '8px 0';
  wrapper.innerHTML = `\
    <label style="font-size:12px;color:#555;margin-right:8px;">Upload PDF for RAG:</label>\
    <input id="pdf-upload" type="file" accept="application/pdf" style="display:inline-block" />\
    <button id="pdf-upload-btn">Upload</button>\
    <span id="pdf-upload-status" style="margin-left:8px;font-size:12px;color:#333"></span>`;
  promptForm.prepend(wrapper);

  const input = document.getElementById('pdf-upload');
  const btn = document.getElementById('pdf-upload-btn');
  const status = document.getElementById('pdf-upload-status');

  btn.addEventListener('click', async function () {
    if (!input.files || input.files.length === 0) {
      status.textContent = 'No file selected';
      return;
    }
    const file = input.files[0];
    const form = new FormData();
    form.append('pdf', file, file.name);
    status.textContent = 'Uploading...';
    try {
      const resp = await fetch('/api/upload_pdf', {
        method: 'POST',
        body: form
      });
      const j = await resp.json();
      if (resp.ok) {
        status.textContent = `Ingested ${j.chunks} chunks`;
      } else {
        status.textContent = `Error: ${j.error || JSON.stringify(j)}`;
      }
    } catch (e) {
      status.textContent = 'Upload failed';
    }
  });
}

window.addEventListener('load', ensurePdfUploader);
setTimeout(ensurePdfUploader, 1500);

// Prevent form submission on Enter
// Add event listeners for the prompt
promptForm.addEventListener("submit", (e) => {
    e.preventDefault();
    handleFormSubmit(e);
    return false;
});

// Add character counter listener
promptInput.addEventListener('input', () => {
    const charCount = promptInput.value.length;
    const counter = document.getElementById('charCounter');
    if (counter) {
        counter.textContent = `${charCount}/2000`;
        counter.style.color = charCount > 2000 ? 'red' : '#666';
    }
});

// Handle file button click
promptForm.querySelector("#add-file-btn").addEventListener("click", () => fileInput.click());