async function sendQuery() {
    const prompt = document.getElementById('userQuery').value;
    const userType = document.getElementById('userType').value;
    const res = await fetch('/api/financial_advice', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({prompt, user_type: userType})
    });
    const data = await res.json();
    document.getElementById('chatResponse').innerText = data.advice + '\nConfidence: ' + (data.confidence || 'N/A');
}

async function uploadChart() {
    const image = document.getElementById('chartImage').files[0];
    const formData = new FormData();
    formData.append('image', image);
    const res = await fetch('/api/chart_analysis', {
        method: 'POST',
        body: formData
    });
    const data = await res.json();
    document.getElementById('chartResponse').innerText = JSON.stringify(data);
}

async function getTrending() {
    const res = await fetch('/api/trending');
    const data = await res.json();
    document.getElementById('trendingStocks').innerText = JSON.stringify(data);
}

async function getMutualFunds() {
    const res = await fetch('/api/mutual_funds');
    const data = await res.json();
    document.getElementById('mutualFunds').innerText = JSON.stringify(data);
}

async function getNews() {
    const res = await fetch('/api/news');
    const data = await res.json();
    document.getElementById('marketNews').innerText = JSON.stringify(data);
}

async function planBudget() {
    const income = Number(document.getElementById('income').value);
    const expenses = Number(document.getElementById('expenses').value);
    const res = await fetch('/api/budget', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({income, expenses})
    });
    const data = await res.json();
    document.getElementById('budgetResponse').innerText = JSON.stringify(data);
}

async function setGoal() {
    const name = document.getElementById('goalName').value;
    const amount = Number(document.getElementById('goalAmount').value);
    const months = Number(document.getElementById('goalMonths').value);
    const res = await fetch('/api/goals', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name, amount, months})
    });
    const data = await res.json();
    getGoals();
}

async function getGoals() {
    const res = await fetch('/api/goals');
    const data = await res.json();
    document.getElementById('goalsList').innerText = JSON.stringify(data.goals);
}

async function addWatchlist() {
    const stock = document.getElementById('watchStock').value;
    const res = await fetch('/api/watchlist', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({stock})
    });
    const data = await res.json();
    getWatchlist();
}

async function getWatchlist() {
    const res = await fetch('/api/watchlist');
    const data = await res.json();
    document.getElementById('watchlistStocks').innerText = JSON.stringify(data.watchlist);
}

async function checkPortfolio() {
    const holdings = document.getElementById('portfolioInput').value;
    const res = await fetch('/api/portfolio_health', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({holdings})
    });
    const data = await res.json();
    document.getElementById('portfolioResponse').innerText = JSON.stringify(data);
}

document.addEventListener('DOMContentLoaded', () => {
    getGoals();
    getWatchlist();
});
