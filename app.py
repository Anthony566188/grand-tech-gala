import os
import oracledb
from flask import Flask, jsonify, render_template, request
from datetime import datetime

app = Flask(__name__)

# Bloco PL/SQL completo
PLSQL_BLOCK = """
DECLARE
    v_limite NUMBER := :limite;
    v_contador NUMBER := 0;

    CURSOR c_promocao IS
        SELECT 
            i.id AS inscricao_id,
            u.nome,
            u.prioridade,
            i.status
        FROM inscricoes i
        INNER JOIN usuarios u ON i.usuario_id = u.id
        WHERE i.status = 'WAITLIST'
        ORDER BY u.prioridade DESC, i.id ASC
        FOR UPDATE OF i.status;

    v_promocao c_promocao%ROWTYPE;
BEGIN
    OPEN c_promocao;
    LOOP
        FETCH c_promocao INTO v_promocao;
        -- Sai do loop se não houver mais ninguém na fila ou se atingir o limite de vagas
        EXIT WHEN c_promocao%NOTFOUND OR v_contador >= v_limite;

        UPDATE inscricoes
        SET status = 'CONFIRMADO'
        WHERE id = v_promocao.inscricao_id;

        INSERT INTO LOG_AUDITORIA (INSCRICAO_ID, MOTIVO, DATA)
        VALUES (
            v_promocao.inscricao_id,
            'Promoção por prioridade: Nível ' || v_promocao.prioridade,
            SYSTIMESTAMP
        );

        v_contador := v_contador + 1;
    END LOOP;
    CLOSE c_promocao;
    COMMIT;
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        RAISE;
END;
"""

def get_connection():
    """Cria conexão usando variáveis de ambiente."""
    user     = os.environ.get("DB_USER", "system")
    password = os.environ.get("DB_PASSWORD", "oracle")
    host     = os.environ.get("DB_HOST", "localhost")
    port     = os.environ.get("DB_PORT", "1521")
    service  = os.environ.get("DB_SERVICE", "xe")
    dsn = f"{host}:{port}/{service}"
    return oracledb.connect(user=user, password=password, dsn=dsn)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/waitlist", methods=["GET"])
def get_waitlist():
    """Retorna todos os usuários na WAITLIST com seus dados."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                i.id,
                u.nome,
                u.email,
                u.prioridade,
                u.saldo,
                i.status,
                i.tipo,
                i.valor_pago
            FROM inscricoes i
            INNER JOIN usuarios u ON i.usuario_id = u.id
            WHERE i.status = 'WAITLIST'
            ORDER BY u.prioridade DESC, i.id ASC
        """)
        rows = cursor.fetchall()
        cols = [d[0].lower() for d in cursor.description]
        result = [dict(zip(cols, row)) for row in rows]
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": result})
    except oracledb.DatabaseError as e:
        error, = e.args
        return jsonify({"success": False, "error": f"Oracle {error.code}: {error.message}"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/confirmados", methods=["GET"])
def get_confirmados():
    """Retorna todos os usuários CONFIRMADOS."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                i.id,
                u.nome,
                u.email,
                u.prioridade,
                i.status,
                i.tipo,
                i.valor_pago
            FROM inscricoes i
            INNER JOIN usuarios u ON i.usuario_id = u.id
            WHERE i.status = 'CONFIRMADO'
            ORDER BY u.prioridade DESC, i.id ASC
        """)
        rows = cursor.fetchall()
        cols = [d[0].lower() for d in cursor.description]
        result = [dict(zip(cols, row)) for row in rows]
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": result})
    except oracledb.DatabaseError as e:
        error, = e.args
        return jsonify({"success": False, "error": f"Oracle {error.code}: {error.message}"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/logs", methods=["GET"])
def get_logs():
    """Retorna os logs de auditoria."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                l.id,
                l.inscricao_id,
                u.nome,
                l.motivo,
                l.data
            FROM log_auditoria l
            INNER JOIN inscricoes i ON l.inscricao_id = i.id
            INNER JOIN usuarios u ON i.usuario_id = u.id
            ORDER BY l.data DESC
        """)
        rows = cursor.fetchall()
        cols = [d[0].lower() for d in cursor.description]
        result = []
        for row in rows:
            d = dict(zip(cols, row))
            # Converte TIMESTAMP para string
            if isinstance(d.get("data"), datetime):
                d["data"] = d["data"].strftime("%d/%m/%Y %H:%M:%S")
            result.append(d)
        cursor.close()
        conn.close()
        return jsonify({"success": True, "data": result})
    except oracledb.DatabaseError as e:
        error, = e.args
        return jsonify({"success": False, "error": f"Oracle {error.code}: {error.message}"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# Bloco PL/SQL completo atualizado para receber o limite
PLSQL_BLOCK = """
DECLARE
    v_limite NUMBER := :limite;
    v_contador NUMBER := 0;

    CURSOR c_promocao IS
        SELECT 
            i.id AS inscricao_id,
            u.nome,
            u.prioridade,
            i.status
        FROM inscricoes i
        INNER JOIN usuarios u ON i.usuario_id = u.id
        WHERE i.status = 'WAITLIST'
        ORDER BY u.prioridade DESC, i.id ASC
        FOR UPDATE OF i.status;

    v_promocao c_promocao%ROWTYPE;
BEGIN
    OPEN c_promocao;
    LOOP
        FETCH c_promocao INTO v_promocao;
        -- Sai do loop se não houver mais ninguém na fila ou se atingir o limite de vagas
        EXIT WHEN c_promocao%NOTFOUND OR v_contador >= v_limite;

        UPDATE inscricoes
        SET status = 'CONFIRMADO'
        WHERE id = v_promocao.inscricao_id;

        INSERT INTO LOG_AUDITORIA (INSCRICAO_ID, MOTIVO, DATA)
        VALUES (
            v_promocao.inscricao_id,
            'Promoção por prioridade: Nível ' || v_promocao.prioridade,
            SYSTIMESTAMP
        );

        v_contador := v_contador + 1;
    END LOOP;
    CLOSE c_promocao;
    COMMIT;
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        RAISE;
END;
"""


@app.route("/processar", methods=["POST"])
def processar():
    """Executa o bloco PL/SQL de promoção por prioridade limitado por vagas."""
    try:
        # Pega o número de vagas enviado pelo frontend
        dados = request.get_json() or {}
        vagas = int(dados.get("vagas", 0))

        if vagas <= 0:
            return jsonify({"success": False, "error": "O número de vagas deve ser maior que zero."}), 400

        conn = get_connection()
        cursor = conn.cursor()

        # Passa a variável 'vagas' para o PL/SQL através do bind ':limite'
        cursor.execute(PLSQL_BLOCK, limite=vagas)

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({
            "success": True,
            "message": f"Processamento concluído! Até {vagas} inscrições foram promovidas."
        })
    except ValueError:
        return jsonify({"success": False, "error": "Valor de vagas inválido."}), 400
    except oracledb.DatabaseError as e:
        error, = e.args
        return jsonify({
            "success": False,
            "error": f"Erro Oracle {error.code}: {error.message}"
        }), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
