/**
 * 工具函数库
 * 包含错误处理、用户反馈、验证等通用功能
 */

// ==================== Toast通知系统 ====================
class ToastManager {
    constructor() {
        this.container = null;
        this.init();
    }
    
    init() {
        // 创建Toast容器
        if (!document.querySelector('.toast-container')) {
            this.container = document.createElement('div');
            this.container.className = 'toast-container';
            document.body.appendChild(this.container);
        } else {
            this.container = document.querySelector('.toast-container');
        }
    }
    
    show(message, type = 'info', duration = 3000) {
        const toast = document.createElement('div');
        toast.className = `toast-notification ${type}`;
        
        const icon = this.getIcon(type);
        toast.innerHTML = `
            <i class="bi ${icon}"></i>
            <span>${message}</span>
        `;
        
        this.container.appendChild(toast);
        
        // 自动移除
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => {
                toast.remove();
            }, 300);
        }, duration);
    }
    
    getIcon(type) {
        const icons = {
            success: 'bi-check-circle-fill',
            error: 'bi-x-circle-fill',
            warning: 'bi-exclamation-triangle-fill',
            info: 'bi-info-circle-fill'
        };
        return icons[type] || icons.info;
    }
    
    success(message, duration) {
        this.show(message, 'success', duration);
    }
    
    error(message, duration) {
        this.show(message, 'error', duration);
    }
    
    warning(message, duration) {
        this.show(message, 'warning', duration);
    }
    
    info(message, duration) {
        this.show(message, 'info', duration);
    }
}

// 全局Toast实例
const toast = new ToastManager();

// ==================== API错误处理 ====================
class APIErrorHandler {
    static handle(error, context = '') {
        console.error(`[API Error] ${context}:`, error);
        
        if (error.response) {
            // HTTP错误响应
            const status = error.response.status;
            const data = error.response.data;
            
            if (status === 400) {
                toast.error('请求参数错误，请检查输入');
            } else if (status === 401) {
                toast.error('请先登录');
                setTimeout(() => {
                    window.location.href = '/login/';
                }, 1500);
            } else if (status === 403) {
                toast.error('您没有权限执行此操作');
            } else if (status === 404) {
                toast.error('请求的资源不存在');
            } else if (status === 429) {
                toast.error('请求过于频繁，请稍后再试');
            } else if (status >= 500) {
                toast.error('服务暂时不可用，请稍后重试');
            } else {
                toast.error(data.error || data.message || '操作失败');
            }
        } else if (error.request) {
            // 网络错误
            toast.error('网络连接失败，请检查网络设置');
        } else {
            // 其他错误
            toast.error(error.message || '操作失败，请重试');
        }
    }
}

// ==================== API客户端（带重试机制） ====================
class APIClient {
    constructor(maxRetries = 2, timeout = 30000) {
        this.maxRetries = maxRetries;
        this.timeout = timeout;
    }
    
    async request(url, options = {}, retryCount = 0) {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), this.timeout);
        
        try {
            const response = await fetch(url, {
                ...options,
                signal: controller.signal,
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken'),
                    ...options.headers
                }
            });
            
            clearTimeout(timeoutId);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            return await response.json();
        } catch (error) {
            clearTimeout(timeoutId);
            
            // 如果是超时错误且还有重试次数
            if (error.name === 'AbortError' && retryCount < this.maxRetries) {
                console.warn(`请求超时，正在重试 (${retryCount + 1}/${this.maxRetries})...`);
                await this.delay(1000 * (retryCount + 1)); // 指数退避
                return this.request(url, options, retryCount + 1);
            }
            
            // 如果是网络错误且还有重试次数
            if (error.message.includes('Failed to fetch') && retryCount < this.maxRetries) {
                console.warn(`网络错误，正在重试 (${retryCount + 1}/${this.maxRetries})...`);
                await this.delay(1000 * (retryCount + 1));
                return this.request(url, options, retryCount + 1);
            }
            
            throw error;
        }
    }
    
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
    
    async get(url, options = {}) {
        return this.request(url, { ...options, method: 'GET' });
    }
    
    async post(url, data, options = {}) {
        return this.request(url, {
            ...options,
            method: 'POST',
            body: JSON.stringify(data)
        });
    }
    
    async put(url, data, options = {}) {
        return this.request(url, {
            ...options,
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }
    
    async delete(url, options = {}) {
        return this.request(url, { ...options, method: 'DELETE' });
    }
}

// 全局API客户端实例
const apiClient = new APIClient();

// ==================== 输入验证 ====================
class Validator {
    static isEmpty(value) {
        return !value || value.trim() === '';
    }
    
    static isValidLength(value, min, max) {
        const length = value.trim().length;
        return length >= min && length <= max;
    }
    
    static isValidEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }
    
    static validateQuestion(question) {
        if (this.isEmpty(question)) {
            return { valid: false, error: '问题不能为空' };
        }
        
        if (!this.isValidLength(question, 2, 200)) {
            return { valid: false, error: '问题长度应在2-200个字符之间' };
        }
        
        return { valid: true };
    }
    
    static validateChatMessage(message) {
        if (this.isEmpty(message)) {
            return { valid: false, error: '消息不能为空' };
        }
        
        if (!this.isValidLength(message, 1, 1000)) {
            return { valid: false, error: '消息长度不能超过1000个字符' };
        }
        
        return { valid: true };
    }
}

// ==================== 防抖和节流 ====================
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// ==================== Cookie工具 ====================
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// ==================== 加载状态管理 ====================
class LoadingManager {
    static loadingElements = new Map();
    static loadingId = 0;
    
    static show(elementOrId, message = '加载中...') {
        let element;
        if (typeof elementOrId === 'string') {
            element = document.getElementById(elementOrId) || document.querySelector(elementOrId);
        } else {
            element = elementOrId;
        }
        
        if (!element) {
            console.warn('LoadingManager: 元素未找到', elementOrId);
            return null;
        }
        
        const id = ++this.loadingId;
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'loading-indicator';
        loadingDiv.innerHTML = `
            <div class="d-flex align-items-center justify-content-center py-3">
                <div class="spinner-border spinner-border-sm text-primary me-2" role="status">
                    <span class="visually-hidden">${message}</span>
                </div>
                <span class="text-muted">${message}</span>
            </div>
        `;
        
        element.appendChild(loadingDiv);
        this.loadingElements.set(id, loadingDiv);
        
        return id;
    }
    
    static hide(id) {
        const loadingDiv = this.loadingElements.get(id);
        if (loadingDiv && loadingDiv.parentNode) {
            loadingDiv.parentNode.removeChild(loadingDiv);
            this.loadingElements.delete(id);
        }
    }
}

// ==================== 本地存储管理 ====================
class StorageManager {
    static set(key, value, expiryMinutes = null) {
        const item = {
            value: value,
            timestamp: Date.now()
        };
        
        if (expiryMinutes) {
            item.expiry = Date.now() + (expiryMinutes * 60 * 1000);
        }
        
        localStorage.setItem(key, JSON.stringify(item));
    }
    
    static get(key) {
        const itemStr = localStorage.getItem(key);
        if (!itemStr) return null;
        
        try {
            const item = JSON.parse(itemStr);
            
            // 检查是否过期
            if (item.expiry && Date.now() > item.expiry) {
                localStorage.removeItem(key);
                return null;
            }
            
            return item.value;
        } catch (e) {
            console.error('解析存储数据失败:', e);
            return null;
        }
    }
    
    static remove(key) {
        localStorage.removeItem(key);
    }
    
    static clear() {
        localStorage.clear();
    }
}

// ==================== 会话存储管理 ====================
class SessionManager {
    static set(key, value) {
        sessionStorage.setItem(key, JSON.stringify(value));
    }
    
    static get(key) {
        const itemStr = sessionStorage.getItem(key);
        if (!itemStr) return null;
        
        try {
            return JSON.parse(itemStr);
        } catch (e) {
            console.error('解析会话数据失败:', e);
            return null;
        }
    }
    
    static remove(key) {
        sessionStorage.removeItem(key);
    }
    
    static clear() {
        sessionStorage.clear();
    }
}

// ==================== 日期格式化 ====================
function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    
    // 小于1分钟
    if (diff < 60000) {
        return '刚刚';
    }
    
    // 小于1小时
    if (diff < 3600000) {
        return `${Math.floor(diff / 60000)}分钟前`;
    }
    
    // 小于1天
    if (diff < 86400000) {
        return `${Math.floor(diff / 3600000)}小时前`;
    }
    
    // 小于7天
    if (diff < 604800000) {
        return `${Math.floor(diff / 86400000)}天前`;
    }
    
    // 格式化为日期
    return date.toLocaleDateString('zh-CN');
}

// ==================== HTML转义 ====================
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// ==================== 导出到全局 ====================
window.toast = toast;
window.APIErrorHandler = APIErrorHandler;
window.apiClient = apiClient;
window.Validator = Validator;
window.debounce = debounce;
window.throttle = throttle;
window.getCookie = getCookie;
window.LoadingManager = LoadingManager;
window.StorageManager = StorageManager;
window.SessionManager = SessionManager;
window.formatDate = formatDate;
window.escapeHtml = escapeHtml;
