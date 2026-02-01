// Funções gerais do sistema
document.addEventListener('DOMContentLoaded', function() {
    // Inicializar tooltips do Bootstrap
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Formatação de valores monetários
    formatarValores();
    
    // Carregar gráficos se existirem
    if (typeof carregarGraficos === 'function') {
        carregarGraficos();
    }
});

// Formatar valores em Reais
function formatarValores() {
    document.querySelectorAll('.valor-monetario').forEach(function(element) {
        let valor = parseFloat(element.textContent || element.value);
        if (!isNaN(valor)) {
            element.textContent = 'R$ ' + valor.toLocaleString('pt-BR', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        }
    });
}

// Função para editar transação (exemplo)
function editarTransacao(id) {
    alert('Funcionalidade de edição em desenvolvimento! ID: ' + id);
}

// Exportar dados
function exportarParaCSV() {
    fetch('/api/transacoes')
        .then(response => response.json())
        .then(data => {
            if (data.length === 0) {
                alert('Nenhuma transação para exportar!');
                return;
            }
            
            // Criar cabeçalho CSV
            let csv = 'ID,Data,Descrição,Débito,Crédito,Valor\n';
            
            // Adicionar dados
            data.forEach(transacao => {
                csv += `${transacao.id},${transacao.data},"${transacao.descricao}",`;
                csv += `${transacao.debito},${transacao.credito},${transacao.valor}\n`;
            });
            
            // Criar blob e fazer download
            const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
            const link = document.createElement('a');
            const url = URL.createObjectURL(blob);
            
            link.setAttribute('href', url);
            link.setAttribute('download', `transacoes_${new Date().toISOString().split('T')[0]}.csv`);
            link.style.visibility = 'hidden';
            
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        })
        .catch(error => {
            console.error('Erro ao exportar:', error);
            alert('Erro ao exportar dados!');
        });
}

// Funções para gráficos
function criarGraficoBalanco(dados) {
    const ctx = document.getElementById('graficoBalanco');
    if (!ctx) return;
    
    new Chart(ctx.getContext('2d'), {
        type: 'bar',
        data: {
            labels: ['Ativo', 'Passivo', 'Patrimônio'],
            datasets: [{
                label: 'Valores (R$)',
                data: [
                    dados.total_ativo || 0,
                    dados.total_passivo || 0,
                    dados.total_patrimonio || 0
                ],
                backgroundColor: [
                    'rgba(40, 167, 69, 0.7)',
                    'rgba(220, 53, 69, 0.7)',
                    'rgba(0, 123, 255, 0.7)'
                ],
                borderColor: [
                    'rgb(40, 167, 69)',
                    'rgb(220, 53, 69)',
                    'rgb(0, 123, 255)'
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return 'R$ ' + value.toLocaleString('pt-BR');
                        }
                    }
                }
            }
        }
    });
}

// Notificações
function mostrarNotificacao(mensagem, tipo = 'info') {
    const container = document.getElementById('notificacoes') || criarContainerNotificacoes();
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${tipo} alert-dismissible fade show`;
    alert.role = 'alert';
    alert.innerHTML = `
        ${mensagem}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    container.appendChild(alert);
    
    // Remover após 5 segundos
    setTimeout(() => {
        if (alert.parentNode) {
            alert.remove();
        }
    }, 5000);
}

function criarContainerNotificacoes() {
    const container = document.createElement('div');
    container.id = 'notificacoes';
    container.style.position = 'fixed';
    container.style.top = '20px';
    container.style.right = '20px';
    container.style.zIndex = '9999';
    container.style.maxWidth = '350px';
    
    document.body.appendChild(container);
    return container;
}