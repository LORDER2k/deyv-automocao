# app.py
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import os
from datetime import datetime
import json

# Importar seu sistema contábil
import sys
sys.path.append('core')
from dados import DadosContabeis
from balanco import BalancoPatrimonial
from dre import DRE
from calculos import CalculosContabeis

# Configuração do Flask
app = Flask(__name__)
app.config['SECRET_KEY'] = 'sua-chave-secreta-aqui'  # Troque por uma chave segura!
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database/contabilidade.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicializar extensões
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Modelos do Banco de Dados
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    empresa = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    transacoes = db.relationship('Transacao', backref='usuario', lazy=True)

class Transacao(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    data = db.Column(db.String(20), nullable=False)
    descricao = db.Column(db.String(200), nullable=False)
    conta_debito = db.Column(db.String(100), nullable=False)
    conta_credito = db.Column(db.String(100), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Empresa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    nome = db.Column(db.String(200), nullable=False)
    cnpj = db.Column(db.String(20))
    periodo = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Rotas da Aplicação
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        if user and user.password == password:  # Em produção, use hash!
            login_user(user)
            return redirect(url_for('dashboard'))
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        empresa = request.form.get('empresa', '')
        
        # Verificar se usuário já existe
        if User.query.filter_by(username=username).first():
            return "Usuário já existe!", 400
        
        # Criar novo usuário
        new_user = User(username=username, email=email, password=password, empresa=empresa)
        db.session.add(new_user)
        db.session.commit()
        
        # Criar empresa associada
        if empresa:
            nova_empresa = Empresa(user_id=new_user.id, nome=empresa, cnpj="", periodo="2024")
            db.session.add(nova_empresa)
            db.session.commit()
        
        login_user(new_user)
        return redirect(url_for('dashboard'))
    
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    # Carregar transações do usuário
    transacoes = Transacao.query.filter_by(user_id=current_user.id).order_by(Transacao.data.desc()).limit(10).all()
    
    # Inicializar sistema contábil com dados do usuário
    dados = DadosContabeis()
    
    # Configurar empresa do usuário
    empresa = Empresa.query.filter_by(user_id=current_user.id).first()
    if empresa:
        dados.definir_empresa(empresa.nome, empresa.cnpj or "00.000.000/0001-00", empresa.periodo or "2024")
    
    # Carregar transações do banco para o sistema
    for transacao in Transacao.query.filter_by(user_id=current_user.id).all():
        dados.registrar_transacao(
            transacao.data,
            transacao.descricao,
            transacao.conta_debito,
            transacao.conta_credito,
            transacao.valor
        )
    
    # Calcular alguns indicadores
    balanco = BalancoPatrimonial(dados)
    dre = DRE(dados)
    
    try:
        resultado_balanco = balanco.gerar()
        resultado_dre = dre.calcular()
        
        indicadores = {
            'total_transacoes': len(dados.transacoes),
            'total_ativo': resultado_balanco.get('total_ativo', 0),
            'total_receitas': resultado_dre.get('total_receitas', 0),
            'resultado': resultado_dre.get('resultado', 0),
            'lucro': resultado_dre.get('lucro', False)
        }
    except:
        indicadores = {
            'total_transacoes': 0,
            'total_ativo': 0,
            'total_receitas': 0,
            'resultado': 0,
            'lucro': False
        }
    
    return render_template('dashboard.html', 
                         transacoes=transacoes, 
                         indicadores=indicadores,
                         empresa=empresa)

@app.route('/transacoes', methods=['GET', 'POST'])
@login_required
def transacoes():
    if request.method == 'POST':
        # Adicionar nova transação
        data = request.form['data']
        descricao = request.form['descricao']
        conta_debito = request.form['conta_debito']
        conta_credito = request.form['conta_credito']
        valor = float(request.form['valor'])
        
        nova_transacao = Transacao(
            user_id=current_user.id,
            data=data,
            descricao=descricao,
            conta_debito=conta_debito,
            conta_credito=conta_credito,
            valor=valor
        )
        
        db.session.add(nova_transacao)
        db.session.commit()
        
        return redirect(url_for('transacoes'))
    
    # Listar todas as transações
    transacoes_lista = Transacao.query.filter_by(user_id=current_user.id).order_by(Transacao.data.desc()).all()
    
    # Contas disponíveis para o formulário
    contas = [
        'caixa', 'bancos', 'clientes', 'estoques', 'equipamentos',
        'fornecedores', 'emprestimos_cp', 'salarios_pagar',
        'capital_social', 'vendas', 'servicos', 'cmv', 'salarios', 'aluguel'
    ]
    
    return render_template('transacoes.html', 
                         transacoes=transacoes_lista, 
                         contas=contas)

@app.route('/balanco')
@login_required
def balanco():
    # Inicializar sistema com dados do usuário
    dados = DadosContabeis()
    
    # Configurar empresa
    empresa = Empresa.query.filter_by(user_id=current_user.id).first()
    if empresa:
        dados.definir_empresa(empresa.nome, empresa.cnpj or "", empresa.periodo or "2024")
    
    # Carregar transações
    for transacao in Transacao.query.filter_by(user_id=current_user.id).all():
        dados.registrar_transacao(
            transacao.data,
            transacao.descricao,
            transacao.conta_debito,
            transacao.conta_credito,
            transacao.valor
        )
    
    # Gerar balanço
    balanco_sistema = BalancoPatrimonial(dados)
    resultado = balanco_sistema.gerar()
    
    return render_template('balanco.html', balanco=resultado)

@app.route('/dre')
@login_required
def dre():
    # Inicializar sistema com dados do usuário
    dados = DadosContabeis()
    
    # Configurar empresa
    empresa = Empresa.query.filter_by(user_id=current_user.id).first()
    if empresa:
        dados.definir_empresa(empresa.nome, empresa.cnpj or "", empresa.periodo or "2024")
    
    # Carregar transações
    for transacao in Transacao.query.filter_by(user_id=current_user.id).all():
        dados.registrar_transacao(
            transacao.data,
            transacao.descricao,
            transacao.conta_debito,
            transacao.conta_credito,
            transacao.valor
        )
    
    # Gerar DRE
    dre_sistema = DRE(dados)
    resultado = dre_sistema.calcular()
    
    return render_template('dre.html', dre=resultado)

@app.route('/api/transacoes', methods=['GET'])
@login_required
def api_transacoes():
    transacoes = Transacao.query.filter_by(user_id=current_user.id).all()
    resultado = []
    
    for t in transacoes:
        resultado.append({
            'id': t.id,
            'data': t.data,
            'descricao': t.descricao,
            'debito': t.conta_debito,
            'credito': t.conta_credito,
            'valor': t.valor
        })
    
    return jsonify(resultado)

@app.route('/api/indicadores')
@login_required
def api_indicadores():
    # Carregar dados
    dados = DadosContabeis()
    
    empresa = Empresa.query.filter_by(user_id=current_user.id).first()
    if empresa:
        dados.definir_empresa(empresa.nome, empresa.cnpj or "", empresa.periodo or "2024")
    
    for transacao in Transacao.query.filter_by(user_id=current_user.id).all():
        dados.registrar_transacao(
            transacao.data,
            transacao.descricao,
            transacao.conta_debito,
            transacao.conta_credito,
            transacao.valor
        )
    
    # Calcular indicadores
    balanco_sis = BalancoPatrimonial(dados)
    dre_sis = DRE(dados)
    calculos = CalculosContabeis(dados)
    
    try:
        balanco_result = balanco_sis.gerar()
        dre_result = dre_sis.calcular()
        indicadores = calculos.calcular_indicadores(balanco_result, dre_result)
        
        return jsonify({
            'success': True,
            'indicadores': indicadores,
            'balanco': {
                'total_ativo': balanco_result.get('total_ativo', 0),
                'total_passivo': balanco_result.get('total_passivo', 0),
                'total_patrimonio': balanco_result.get('total_patrimonio', 0)
            },
            'dre': {
                'total_receitas': dre_result.get('total_receitas', 0),
                'total_despesas': dre_result.get('total_despesas', 0),
                'resultado': dre_result.get('resultado', 0)
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# Rota para inicializar banco de dados
@app.route('/init-db')
def init_db():
    db.create_all()
    return "Banco de dados inicializado!"

if __name__ == '__main__':
    # Criar diretórios se não existirem
    os.makedirs('database', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    
    # Criar banco de dados
    with app.app_context():
        db.create_all()
    
    app.run(debug=True, port=5000)