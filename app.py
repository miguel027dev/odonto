from functools import wraps
import os

import secrets
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'receita-odonto-dev-change-me')
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.environ.get('SESSION_COOKIE_SECURE', '0') == '1',
)

GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID', '').strip()
GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET', '').strip()
GOOGLE_CONFIGURED = bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)

GOOGLE_AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
GOOGLE_TOKEN_URL = 'https://oauth2.googleapis.com/token'
GOOGLE_USERINFO_URL = 'https://openidconnect.googleapis.com/v1/userinfo'

MEDICAMENTOS = {
    'amoxicilina': {
        'nome': 'Amoxicilina',
        'classe': 'Antibiótico beta-lactâmico · Penicilina',
        'via': 'Oral',
        'formas': 'Cápsulas, comprimidos e suspensão oral',
        'indicacoes': 'Infecções bacterianas suscetíveis, conforme avaliação profissional.',
        'alertas': ['Alergia a penicilinas/cefalosporinas', 'Uso somente com orientação profissional'],
        'relacionados': ['Ampicilina', 'Penicilina V', 'Oxacilina']
    },
    'ibuprofeno': {
        'nome': 'Ibuprofeno',
        'classe': 'Anti-inflamatório não esteroidal (AINE)',
        'via': 'Oral',
        'formas': 'Comprimidos, cápsulas e suspensão oral',
        'indicacoes': 'Dor e inflamação, conforme avaliação profissional.',
        'alertas': ['Atenção a histórico gastrointestinal', 'Avaliar função renal e interações'],
        'relacionados': ['Naproxeno', 'Diclofenaco', 'Cetoprofeno']
    },
    'nimesulida': {
        'nome': 'Nimesulida',
        'classe': 'Anti-inflamatório não esteroidal (AINE)',
        'via': 'Oral',
        'formas': 'Comprimidos, gotas e suspensão',
        'indicacoes': 'Dor e inflamação em situações selecionadas.',
        'alertas': ['Requer atenção especial à função hepática', 'Restrições variam por idade e país'],
        'relacionados': ['Ibuprofeno', 'Naproxeno', 'Diclofenaco']
    },
    'dexametasona': {
        'nome': 'Dexametasona',
        'classe': 'Corticosteroide',
        'via': 'Oral / outras vias conforme apresentação',
        'formas': 'Comprimidos, solução oral e apresentações injetáveis',
        'indicacoes': 'Condições inflamatórias e imunológicas, conforme avaliação profissional.',
        'alertas': ['Pode alterar glicemia e resposta imune', 'Uso deve considerar duração e condição clínica'],
        'relacionados': ['Prednisona', 'Prednisolona', 'Hidrocortisona']
    },
    'clindamicina': {
        'nome': 'Clindamicina',
        'classe': 'Antibiótico · Lincosamida',
        'via': 'Oral',
        'formas': 'Cápsulas e solução oral; outras apresentações existem',
        'indicacoes': 'Infecções bacterianas suscetíveis, inclusive algumas odontogênicas.',
        'alertas': ['Risco de efeitos gastrointestinais importantes', 'Uso somente com prescrição'],
        'relacionados': ['Lincomicina']
    },
    'paracetamol': {
        'nome': 'Paracetamol',
        'classe': 'Analgésico e antitérmico',
        'via': 'Oral',
        'formas': 'Comprimidos, gotas e suspensão',
        'indicacoes': 'Dor e febre.',
        'alertas': ['Atenção à soma de produtos que também contenham paracetamol', 'Avaliar função hepática'],
        'relacionados': ['Dipirona (classe diferente, uso analgésico/antitérmico)']
    },
    'tramadol': {
        'nome': 'Tramadol',
        'classe': 'Analgésico opioide de prescrição',
        'via': 'Oral',
        'formas': 'Cápsulas, comprimidos e gotas, conforme fabricante',
        'indicacoes': 'Dor de maior intensidade, mediante avaliação profissional.',
        'alertas': ['Medicamento controlado', 'Pode causar sedação e interações relevantes'],
        'relacionados': ['Outros opioides exigem avaliação e controle profissional']
    },
    'claritromicina': {
        'nome': 'Claritromicina',
        'classe': 'Antibiótico · Macrolídeo',
        'via': 'Oral',
        'formas': 'Comprimidos e suspensão oral',
        'indicacoes': 'Infecções bacterianas suscetíveis.',
        'alertas': ['Pode interagir com diversos medicamentos', 'Avaliar função hepática e cardíaca quando indicado'],
        'relacionados': ['Azitromicina', 'Eritromicina']
    },
    'cetorolaco': {
        'nome': 'Cetorolaco',
        'classe': 'Anti-inflamatório não esteroidal (AINE)',
        'via': 'Oral / outras vias conforme apresentação',
        'formas': 'Comprimidos e outras apresentações',
        'indicacoes': 'Dor aguda em situações selecionadas.',
        'alertas': ['Uso geralmente restrito a curto período', 'Atenção a risco gastrointestinal e renal'],
        'relacionados': ['Ibuprofeno', 'Naproxeno', 'Diclofenaco']
    },
}

ALIASES = {
    'toragesic': 'cetorolaco',
    'toragisic': 'cetorolaco',
    'amoxilina': 'amoxicilina',
    'clindamisina': 'clindamicina',
}


def normalize_med(value: str) -> str:
    key = (value or '').strip().lower()
    return ALIASES.get(key, key)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('user'):
            session['next_after_login'] = request.full_path.rstrip('?') or url_for('index')
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_user():
    return {
        'current_user': session.get('user'),
        'google_configured': GOOGLE_CONFIGURED,
    }


@app.get('/login')
def login():
    if session.get('user'):
        return redirect(url_for('index'))
    return render_template('login.html')


@app.get('/auth/google')
def auth_google():
    if not GOOGLE_CONFIGURED:
        return redirect(url_for('login', erro='google-nao-configurado'))

    state = secrets.token_urlsafe(32)
    session['oauth_state'] = state
    redirect_uri = url_for('auth_google_callback', _external=True)
    params = {
        'client_id': GOOGLE_CLIENT_ID,
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'scope': 'openid email profile',
        'state': state,
        'prompt': 'select_account',
    }
    return redirect(f"{GOOGLE_AUTH_URL}?{urlencode(params)}")


@app.get('/auth/google/callback')
def auth_google_callback():
    if not GOOGLE_CONFIGURED:
        return redirect(url_for('login', erro='google-nao-configurado'))

    expected_state = session.pop('oauth_state', None)
    returned_state = request.args.get('state')
    code = request.args.get('code')
    if not expected_state or not returned_state or not secrets.compare_digest(expected_state, returned_state) or not code:
        return redirect(url_for('login', erro='falha-google'))

    redirect_uri = url_for('auth_google_callback', _external=True)
    try:
        token_response = requests.post(
            GOOGLE_TOKEN_URL,
            data={
                'code': code,
                'client_id': GOOGLE_CLIENT_ID,
                'client_secret': GOOGLE_CLIENT_SECRET,
                'redirect_uri': redirect_uri,
                'grant_type': 'authorization_code',
            },
            timeout=12,
        )
        token_response.raise_for_status()
        access_token = token_response.json().get('access_token')
        if not access_token:
            raise RuntimeError('Google não retornou access_token')

        user_response = requests.get(
            GOOGLE_USERINFO_URL,
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=12,
        )
        user_response.raise_for_status()
        userinfo = user_response.json()
    except (requests.RequestException, ValueError, RuntimeError):
        return redirect(url_for('login', erro='falha-google'))

    if not userinfo or not userinfo.get('email'):
        return redirect(url_for('login', erro='sem-email'))

    # Sem whitelist por domínio: qualquer conta Google pode entrar.
    session['user'] = {
        'sub': userinfo.get('sub', ''),
        'name': userinfo.get('name') or userinfo.get('email'),
        'email': userinfo.get('email'),
        'picture': userinfo.get('picture', ''),
    }
    destination = session.pop('next_after_login', None) or url_for('index')
    if not destination.startswith('/'):
        destination = url_for('index')
    return redirect(destination)


@app.get('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/')
@login_required
def index():
    return render_template('index.html', medicamentos=MEDICAMENTOS)


@app.post('/selecionar')
@login_required
def selecionar():
    med = normalize_med(request.form.get('medicamento', ''))
    if med not in MEDICAMENTOS:
        return redirect(url_for('index', erro='Medicamento não encontrado'))
    session['medicamento'] = med
    session.pop('paciente', None)
    return redirect(url_for('paciente'))


@app.route('/paciente', methods=['GET', 'POST'])
@login_required
def paciente():
    med = session.get('medicamento')
    if not med:
        return redirect(url_for('index'))

    if request.method == 'POST':
        session['paciente'] = {
            'nome': request.form.get('nome', '').strip(),
            'idade': request.form.get('idade', '').strip(),
            'peso': request.form.get('peso', '').strip(),
            'sexo': request.form.get('sexo', '').strip(),
            'condicao': request.form.get('condicao', '').strip(),
            'observacoes': request.form.get('observacoes', '').strip(),
        }
        return redirect(url_for('resultado'))

    return render_template('paciente.html', medicamento=MEDICAMENTOS[med])


@app.route('/resultado')
@login_required
def resultado():
    med = session.get('medicamento')
    paciente = session.get('paciente')
    if not med or not paciente:
        return redirect(url_for('index'))
    return render_template(
        'resultado.html',
        medicamento=MEDICAMENTOS[med],
        paciente=paciente,
    )


@app.get('/api/medicamentos')
@login_required
def api_medicamentos():
    q = request.args.get('q', '').strip().lower()
    itens = []
    for key, data in MEDICAMENTOS.items():
        if not q or q in key or q in data['nome'].lower() or q in data['classe'].lower():
            itens.append({'id': key, 'nome': data['nome'], 'classe': data['classe']})
    return jsonify(itens[:12])


@app.get('/nova-busca')
@login_required
def nova_busca():
    # Mantém o login Google e limpa somente o fluxo clínico atual.
    session.pop('medicamento', None)
    session.pop('paciente', None)
    return redirect(url_for('index'))


@app.get('/healthz')
def healthz():
    return jsonify({'status': 'ok', 'google_oauth_configured': GOOGLE_CONFIGURED})


if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_DEBUG') == '1',
    )
