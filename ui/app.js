// Particles configuration
particlesJS('particles-js', {
    "particles": {
        "number": { "value": 80, "density": { "enable": true, "value_area": 800 } },
        "color": { "value": "#00f2ff" },
        "shape": { "type": "circle" },
        "opacity": { "value": 0.2, "random": false },
        "size": { "value": 2, "random": true },
        "line_linked": { "enable": true, "distance": 150, "color": "#00f2ff", "opacity": 0.1, "width": 1 },
        "move": { "enable": true, "speed": 1, "direction": "none", "random": false, "straight": false, "out_mode": "out", "bounce": false }
    },
    "interactivity": {
        "detect_on": "canvas",
        "events": { "onhover": { "enable": true, "mode": "grab" }, "onclick": { "enable": true, "mode": "push" }, "resize": true },
        "modes": { "grab": { "distance": 140, "line_linked": { "opacity": 1 } }, "push": { "particles_nb": 4 } }
    },
    "retina_detect": true
});

// Typing effect for terminal
const typingText = document.getElementById('typing-text');
const messages = [
    "System standby. Ready for input sequence...",
    "Neural Engine 2.0-flash active.",
    "Accessing California Code of Regulations...",
    "Vector space initialized. 768 dimensions mapped.",
    "Ready for analysis execution."
];
let messageIndex = 0;

function typeMessage() {
    const text = messages[messageIndex];
    typingText.textContent = '';
    let i = 0;
    
    const interval = setInterval(() => {
        typingText.textContent += text[i];
        i++;
        if (i === text.length) {
            clearInterval(interval);
            setTimeout(() => {
                messageIndex = (messageIndex + 1) % messages.length;
                typeMessage();
            }, 3000);
        }
    }, 50);
}

// Stats Counter Animation
function animateValue(obj, start, end, duration) {
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        obj.innerHTML = Math.floor(progress * (end - start) + start).toLocaleString();
        if (progress < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    typeMessage();
    
    const indexedProtocols = document.getElementById('indexed-protocols');
    const vectorDims = document.getElementById('vector-dims');
    
    setTimeout(() => {
        animateValue(indexedProtocols, 0, 6540, 2000);
        animateValue(vectorDims, 0, 768, 1500);
    }, 500);
});

// Execute button interaction
const executeBtn = document.querySelector('.execute-btn');
executeBtn.addEventListener('click', () => {
    const query = document.getElementById('query-input').value;
    if (query) {
        typingText.textContent = `Executing analysis for: "${query}"...`;
        // In a real app, this would trigger an API call
    }
});
