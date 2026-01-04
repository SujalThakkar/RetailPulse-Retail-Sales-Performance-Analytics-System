// Analytics Page JavaScript

let salesChart, categoryChart;

function loadSalesChart(days = 30) {
    fetch(`/analytics/api/sales-chart?days=${days}`)
        .then(response => response.json())
        .then(data => {
            const ctx = document.getElementById('salesChart');
            if (!ctx) return;
            
            // Destroy existing chart
            if (salesChart) {
                salesChart.destroy();
            }
            
            salesChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.labels,
                    datasets: [
                        {
                            label: 'Revenue',
                            data: data.revenue,
                            borderColor: 'rgb(13, 110, 253)',
                            backgroundColor: 'rgba(13, 110, 253, 0.1)',
                            tension: 0.4,
                            fill: true
                        },
                        {
                            label: 'Profit',
                            data: data.profit,
                            borderColor: 'rgb(25, 135, 84)',
                            backgroundColor: 'rgba(25, 135, 84, 0.1)',
                            tension: 0.4,
                            fill: true
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        title: {
                            display: true,
                            text: `Sales Trend (Last ${days} Days)`
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                callback: function(value) {
                                    return '₹' + value.toFixed(0);
                                }
                            }
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Sales chart error:', error);
        });
}

function loadCategoryChart(days = 30) {
    fetch(`/analytics/api/category-chart?days=${days}`)
        .then(response => response.json())
        .then(data => {
            const ctx = document.getElementById('categoryChart');
            if (!ctx) return;
            
            // Destroy existing chart
            if (categoryChart) {
                categoryChart.destroy();
            }
            
            categoryChart = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: data.labels,
                    datasets: [{
                        data: data.data,
                        backgroundColor: [
                            'rgba(13, 110, 253, 0.8)',
                            'rgba(25, 135, 84, 0.8)',
                            'rgba(255, 193, 7, 0.8)',
                            'rgba(220, 53, 69, 0.8)',
                            'rgba(13, 202, 240, 0.8)',
                            'rgba(108, 117, 125, 0.8)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        },
                        title: {
                            display: true,
                            text: 'Sales by Category'
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    return context.label + ': ₹' + context.parsed.toFixed(2);
                                }
                            }
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Category chart error:', error);
        });
}

// Initialize charts on page load
document.addEventListener('DOMContentLoaded', function() {
    const salesChartElement = document.getElementById('salesChart');
    const categoryChartElement = document.getElementById('categoryChart');
    
    if (salesChartElement && categoryChartElement) {
        // Charts will be loaded by inline script in template
    }
});
