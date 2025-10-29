// Rich Text Editor Initialization
function initializeRichTextEditor() {
    const script = document.createElement('script');
    script.src = 'https://cdn.quilljs.com/1.3.6/quill.js';
    document.head.appendChild(script);

    const link = document.createElement('link');
    link.href = 'https://cdn.quilljs.com/1.3.6/quill.snow.css';
    link.rel = 'stylesheet';
    document.head.appendChild(link);

    script.onload = () => {
        const editor = new Quill('#editor', {
            theme: 'snow',
            modules: {
                toolbar: [
                    [{ 'header': [1, 2, 3, false] }],
                    ['bold', 'italic', 'underline', 'strike'],
                    [{ 'color': [] }, { 'background': [] }],
                    [{ 'list': 'ordered'}, { 'list': 'bullet' }],
                    ['link', 'image', 'video'],
                    ['clean']
                ]
            }
        });

        // Save content when submitting
        const form = document.querySelector('form');
        const contentInput = document.createElement('input');
        contentInput.type = 'hidden';
        contentInput.name = 'content';
        form.appendChild(contentInput);

        form.onsubmit = () => {
            contentInput.value = editor.root.innerHTML;
        };
    };
}

// Real-time Comments System
class RealtimeComments {
    constructor(articleId) {
        this.articleId = articleId;
        this.commentsList = document.querySelector('.comments-list');
        this.commentForm = document.querySelector('.comment-form');
        this.setupEventListeners();
        this.loadComments();
        this.setupPolling();
    }

    setupEventListeners() {
        this.commentForm.addEventListener('submit', (e) => {
            e.preventDefault();
            this.submitComment();
        });
    }

    async loadComments() {
        try {
            const response = await fetch(`/api/comment_article/${this.articleId}`);
            const data = await response.json();
            this.renderComments(data.comments);
        } catch (error) {
            console.error('Error loading comments:', error);
        }
    }

    renderComments(comments) {
        this.commentsList.innerHTML = comments.map(comment => `
            <div class="comment animate-fadeInUp" data-comment-id="${comment.id}">
                <div class="comment-header">
                    <div class="comment-author">
                        <div class="author-avatar">${comment.author[0].toUpperCase()}</div>
                        <div class="author-info">
                            <strong>${comment.author}</strong>
                            <small>${new Date(comment.created_at).toLocaleString()}</small>
                        </div>
                    </div>
                    ${comment.canDelete ? `
                        <button class="btn btn-link text-danger btn-sm delete-comment" 
                                onclick="commentsSystem.deleteComment(${comment.id})">
                            <i class="fas fa-trash"></i>
                        </button>
                    ` : ''}
                </div>
                <div class="comment-content">${comment.content}</div>
            </div>
        `).join('');
    }

    async submitComment() {
        const content = this.commentForm.querySelector('textarea').value.trim();
        if (!content) return;

        try {
            const response = await fetch(`/api/comment_article/${this.articleId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ content })
            });
            const data = await response.json();
            
            if (data.success) {
                this.commentForm.reset();
                this.loadComments();
            }
        } catch (error) {
            console.error('Error submitting comment:', error);
        }
    }

    async deleteComment(commentId) {
        if (!confirm('Are you sure you want to delete this comment?')) return;

        try {
            const response = await fetch(`/api/comment_article/${this.articleId}/${commentId}`, {
                method: 'DELETE'
            });
            
            if (response.ok) {
                this.loadComments();
            }
        } catch (error) {
            console.error('Error deleting comment:', error);
        }
    }

    setupPolling() {
        setInterval(() => this.loadComments(), 30000); // Poll every 30 seconds
    }
}

// Article Sharing System
class ArticleSharing {
    constructor() {
        this.shareButtons = document.querySelectorAll('.share-btn');
        this.setupShareButtons();
    }

    setupShareButtons() {
        this.shareButtons.forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                const platform = btn.dataset.platform;
                const url = window.location.href;
                const title = document.title;

                this.shareArticle(platform, url, title);
            });
        });
    }

    shareArticle(platform, url, title) {
        const encodedUrl = encodeURIComponent(url);
        const encodedTitle = encodeURIComponent(title);

        const shareUrls = {
            twitter: `https://twitter.com/intent/tweet?url=${encodedUrl}&text=${encodedTitle}`,
            facebook: `https://www.facebook.com/sharer/sharer.php?u=${encodedUrl}`,
            linkedin: `https://www.linkedin.com/shareArticle?url=${encodedUrl}&title=${encodedTitle}`,
            whatsapp: `https://wa.me/?text=${encodedTitle}%20${encodedUrl}`
        };

        if (shareUrls[platform]) {
            window.open(shareUrls[platform], '_blank', 'width=600,height=400');
        }
    }
}

// Tag System
class TagSystem {
    constructor() {
        this.tagInput = document.querySelector('#tagInput');
        this.tagContainer = document.querySelector('#tagContainer');
        this.tags = new Set();
        this.setupEventListeners();
    }

    setupEventListeners() {
        this.tagInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ',') {
                e.preventDefault();
                this.addTag();
            }
        });
    }

    addTag() {
        const tag = this.tagInput.value.trim().toLowerCase();
        if (tag && !this.tags.has(tag)) {
            this.tags.add(tag);
            this.renderTags();
            this.tagInput.value = '';
        }
    }

    removeTag(tag) {
        this.tags.delete(tag);
        this.renderTags();
    }

    renderTags() {
        this.tagContainer.innerHTML = Array.from(this.tags).map(tag => `
            <span class="tag">
                ${tag}
                <button type="button" onclick="tagSystem.removeTag('${tag}')">&times;</button>
            </span>
        `).join('');

        // Update hidden input for form submission
        const tagInput = document.querySelector('input[name="tags"]');
        tagInput.value = Array.from(this.tags).join(',');
    }
}

// Reading Time Estimator
function estimateReadingTime(content) {
    const wordsPerMinute = 200;
    const words = content.trim().split(/\s+/).length;
    const minutes = Math.ceil(words / wordsPerMinute);
    
    const readingTime = document.querySelector('.reading-time');
    readingTime.innerHTML = `
        <i class="fas fa-clock"></i>
        ${minutes} min read
    `;
}

// Related Articles System
class RelatedArticles {
    constructor(articleId, category, tags) {
        this.articleId = articleId;
        this.category = category;
        this.tags = tags;
        this.container = document.querySelector('.related-articles');
        this.loadRelatedArticles();
    }

    async loadRelatedArticles() {
        try {
            const response = await fetch(`/api/related_articles/${this.articleId}?category=${this.category}&tags=${this.tags}`);
            const data = await response.json();
            this.renderRelatedArticles(data.articles);
        } catch (error) {
            console.error('Error loading related articles:', error);
        }
    }

    renderRelatedArticles(articles) {
        if (!articles.length) {
            this.container.innerHTML = '<p class="text-muted">No related articles found</p>';
            return;
        }

        this.container.innerHTML = articles.map(article => `
            <div class="related-article-card animate-fadeInUp">
                <div class="related-article-header">
                    <img src="${article.image_url || '/static/images/default-article.jpg'}" 
                         alt="${article.title}" class="related-article-image">
                    <div class="category-badge">${article.category}</div>
                </div>
                <div class="related-article-body">
                    <h6 class="related-article-title">
                        <a href="/view_article/${article.id}">${article.title}</a>
                    </h6>
                    <p class="related-article-excerpt">${article.content.substring(0, 100)}...</p>
                    <div class="related-article-meta">
                        <span><i class="fas fa-user"></i> ${article.author}</span>
                        <span><i class="fas fa-calendar"></i> ${new Date(article.created_at).toLocaleDateString()}</span>
                    </div>
                </div>
            </div>
        `).join('');
    }
}

// Initialize all systems
document.addEventListener('DOMContentLoaded', () => {
    // Initialize Rich Text Editor if we're on the edit/create page
    if (document.querySelector('#editor')) {
        initializeRichTextEditor();
    }

    // Initialize Comments System if we're on the view page
    const articleId = document.querySelector('[data-article-id]')?.dataset.articleId;
    if (articleId) {
        window.commentsSystem = new RealtimeComments(articleId);
        
        // Initialize Related Articles
        const category = document.querySelector('[data-category]')?.dataset.category;
        const tags = document.querySelector('[data-tags]')?.dataset.tags;
        new RelatedArticles(articleId, category, tags);

        // Initialize Article Sharing
        new ArticleSharing();

        // Estimate Reading Time
        const content = document.querySelector('.article-content').textContent;
        estimateReadingTime(content);
    }

    // Initialize Tag System if we're on the edit/create page
    if (document.querySelector('#tagInput')) {
        window.tagSystem = new TagSystem();
    }
});