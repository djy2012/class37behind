import os
import sys
import traceback
from flask import Flask, jsonify, request, render_template, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

print("=" * 60)
print("🚀 南宁二中2025级37班 - 班级优化大师")
print("🔧 后端服务启动中...")
print("=" * 60)

# Deta 环境特殊配置
if 'DETA_RUNTIME' in os.environ:
    # 生产环境配置 - Deta 平台
    from flask import Flask
    from flask_cors import CORS
    
    app = Flask(__name__, 
                template_folder='../.', 
                static_folder='../.',
                static_url_path='')
    
    # 配置 CORS，允许所有来源访问
    CORS(app)
    
    # 生产环境密钥
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'production-secret-key')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
else:
    # 本地开发环境 - 保持你原来的配置
    from flask import Flask
    from flask_cors import CORS
    
    app = Flask(__name__, 
                template_folder='.', 
                static_folder='.',
                static_url_path='')
    
    # 你原来的 CORS 配置
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"]
        }
    })
    
    # 你原来的其他配置
    class Config:
        SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
        
        # 数据库配置
        @property
        def SQLALCHEMY_DATABASE_URI(self):
            database_url = os.environ.get('DATABASE_URL')
            if database_url:
                if database_url.startswith("postgres://"):
                    return database_url.replace("postgres://", "postgresql://", 1)
                return database_url
            
            # 开发环境使用 SQLite
            basedir = os.path.abspath(os.path.dirname(__file__))
            db_path = os.path.join(basedir, 'app.db')
            print(f"📁 数据库路径: {db_path}")
            return f'sqlite:///{db_path}'
        
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        
        # 教师账户配置
        TEACHER_USERNAME = os.environ.get('TEACHER_USERNAME') or 'admin'
        TEACHER_PASSWORD = os.environ.get('TEACHER_PASSWORD') or 'password'
    
    # 加载配置
    app.config.from_object(Config())

# 初始化扩展
db = SQLAlchemy(app)

# 🔧 修复2: 详细的CORS头处理
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,X-Requested-With,Accept,Origin')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    response.headers.add('Access-Control-Max-Age', '86400')
    return response

# 数据库模型
class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    student_id = db.Column(db.String(20), unique=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'))
    total_score = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    group = db.relationship('Group', back_populates='students')
    score_records = db.relationship('ScoreRecord', back_populates='student', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'student_id': self.student_id,
            'group_id': self.group_id,
            'total_score': self.total_score,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'group_name': self.group.name if self.group else '未分组'
        }

class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(200), default='学习小组')
    total_score = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    students = db.relationship('Student', back_populates='group', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'total_score': self.total_score,
            'student_count': len(self.students),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class ScoreOption(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(10), nullable=False)
    value = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'value': self.value,
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class ScoreRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    score_option_id = db.Column(db.Integer, db.ForeignKey('score_option.id'), nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    student = db.relationship('Student', back_populates='score_records')
    score_option = db.relationship('ScoreOption')
    
    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'score_option_id': self.score_option_id,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'score_option': self.score_option.to_dict() if self.score_option else None,
            'student_name': self.student.name if self.student else None
        }

# 🔧 修复3: 安全的数据库初始化
def init_database():
    """初始化数据库"""
    try:
        print("🗃️ 开始初始化数据库...")
        
        # 创建所有表
        db.create_all()
        print("✅ 数据库表创建完成")
        
        # 检查是否已有数据
        if Teacher.query.first():
            print("✅ 数据库已初始化，跳过数据填充")
            return True
            
        print("开始填充示例数据...")
        
        # 创建示例小组
        groups_data = [
            {'name': '第一组', 'description': '学习小组'},
            {'name': '第二组', 'description': '创新小组'},
            {'name': '第三组', 'description': '进步小组'},
            {'name': '第四组', 'description': '精英小组'},
            {'name': '第五组', 'description': '奋进小组'}
        ]
        
        groups = []
        for group_data in groups_data:
            group = Group(**group_data)
            db.session.add(group)
            groups.append(group)
        
        db.session.flush()
        
        # 创建示例学生
        students_data = [
            {'name': '李小明', 'total_score': 95},
            {'name': '张伟', 'total_score': 88},
            {'name': '王芳', 'total_score': 92},
            {'name': '刘洋', 'total_score': 78},
            {'name': '陈静', 'total_score': 85}
        ]
        
        for i, student_data in enumerate(students_data):
            student_id = f"S{i+1:03d}"
            student = Student(
                name=student_data['name'],
                student_id=student_id,
                total_score=student_data['total_score']
            )
            if groups:  # 确保有小组可分配
                student.group_id = groups[i % len(groups)].id
            db.session.add(student)
        
        # 初始化默认评分选项
        default_options = [
            {'type': 'add', 'value': 5, 'reason': '作业优秀'},
            {'type': 'add', 'value': 3, 'reason': '课堂表现好'},
            {'type': 'add', 'value': 2, 'reason': '帮助同学'},
            {'type': 'subtract', 'value': 5, 'reason': '不交作业'},
            {'type': 'subtract', 'value': 3, 'reason': '违反纪律'},
            {'type': 'subtract', 'value': 2, 'reason': '迟到'}
        ]
        
        for option_data in default_options:
            option = ScoreOption(**option_data)
            db.session.add(option)
        
        # 初始化教师账户
        teacher_username = os.environ.get('TEACHER_USERNAME', 'admin')
        teacher_password = os.environ.get('TEACHER_PASSWORD', 'password')
        teacher = Teacher(username=teacher_username)
        teacher.set_password(teacher_password)
        db.session.add(teacher)
        
        # 提交所有更改
        db.session.commit()
        
        print(f"✅ 数据库初始化完成：创建了 {len(groups_data)} 个小组和 {len(students_data)} 个学生")
        return True
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        traceback.print_exc()
        db.session.rollback()
        return False

# 🔧 修复4: 在应用上下文中初始化数据库
print("🔄 初始化数据库...")
with app.app_context():
    try:
        db_initialized = init_database()
        if db_initialized:
            print("✅ 数据库初始化成功")
        else:
            print("⚠️ 数据库初始化失败，但应用将继续运行")
    except Exception as e:
        print(f"❌ 数据库初始化异常: {e}")

# 辅助函数
def get_or_404(model, id):
    instance = db.session.get(model, id)
    if instance is None:
        from flask import abort
        abort(404)
    return instance

# 🔧 修复5: 静态文件服务 - 避免与API路由冲突
@app.route('/')
def index():
    return render_template('index.html')

# 🔧 修复6: 添加全局OPTIONS处理器
@app.route('/api', methods=['OPTIONS'])
@app.route('/api/', methods=['OPTIONS'])
@app.route('/api/<path:path>', methods=['OPTIONS'])
def handle_options(path=None):
    """处理所有OPTIONS预检请求"""
    return '', 200

# 🔧 修复7: 添加连接测试路由
@app.route('/api/debug')
def debug_info():
    """调试信息端点"""
    return jsonify({
        'success': True,
        'message': '后端服务正常运行',
        'endpoints': [
            '/api/health',
            '/api/test',
            '/api/students',
            '/api/groups',
            '/api/teacher_login'
        ],
        'database_uri': app.config['SQLALCHEMY_DATABASE_URI'],
        'timestamp': datetime.utcnow().isoformat()
    })

@app.route('/api/test')
def test_api():
    """API测试端点"""
    return jsonify({
        'success': True,
        'message': 'API连接测试成功',
        'timestamp': datetime.utcnow().isoformat()
    })

# 健康检查
@app.route('/api/health', methods=['GET', 'OPTIONS'])
def health_check():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        # 测试数据库连接
        try:
            db.session.execute('SELECT 1')
            db_status = 'connected'
            db_error = None
        except Exception as db_error:
            db_status = 'disconnected'
            db_error = str(db_error)
        
        return jsonify({
            'status': 'healthy',
            'message': '班级优化大师API运行正常',
            'database': db_status,
            'database_error': db_error,
            'database_type': 'PostgreSQL' if 'postgresql' in str(app.config['SQLALCHEMY_DATABASE_URI']) else 'SQLite',
            'timestamp': datetime.utcnow().isoformat(),
            'python_version': sys.version,
            'environment': 'Deta' if 'DETA_RUNTIME' in os.environ else 'Development'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'健康检查失败: {str(e)}'
        }), 500

# 🔧 修复8: 改进的静态文件服务
@app.route('/<path:filename>')
def serve_static(filename):
    # 不处理API请求
    if filename.startswith('api/'):
        from flask import abort
        abort(404)
    
    # 处理HTML文件请求
    if filename.endswith('.html'):
        if filename == 'student_management.html':
            return render_template('student_management.html')
        elif filename == 'group_management.html':
            return render_template('group_management.html')
        elif filename == 'leaderboard.html':
            return render_template('leaderboard.html')
        else:
            return render_template('index.html')
    
    # 尝试提供静态文件
    try:
        return send_from_directory('.', filename)
    except:
        return render_template('index.html')

# API 路由
@app.route('/api/teacher_login', methods=['POST', 'OPTIONS'])
def teacher_login():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请求数据为空'
            }), 400
            
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({
                'success': False,
                'message': '用户名和密码不能为空'
            }), 400
        
        # 检查默认教师账户
        teacher_username = os.environ.get('TEACHER_USERNAME', 'admin')
        teacher_password = os.environ.get('TEACHER_PASSWORD', 'password')
        
        if username == teacher_username and password == teacher_password:
            teacher_data = {
                'id': 1,
                'username': username,
                'created_at': datetime.utcnow().isoformat()
            }
            return jsonify({
                'success': True,
                'message': '登录成功',
                'teacher': teacher_data
            })
        
        # 检查数据库中的教师账户
        teacher = Teacher.query.filter_by(username=username).first()
        if teacher and teacher.check_password(password):
            return jsonify({
                'success': True,
                'message': '登录成功',
                'teacher': teacher.to_dict()
            })
        else:
            return jsonify({
                'success': False,
                'message': '用户名或密码错误'
            }), 401
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登录过程出错: {str(e)}'
        }), 500

@app.route('/api/check_auth', methods=['GET', 'OPTIONS'])
def check_auth():
    if request.method == 'OPTIONS':
        return '', 200
    return jsonify({
        'success': True,
        'message': '认证检查通过'
    })

@app.route('/api/students', methods=['GET', 'OPTIONS'])
def get_students():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        students = Student.query.all()
        return jsonify({
            'success': True,
            'students': [student.to_dict() for student in students]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取学生列表失败: {str(e)}'
        }), 500

@app.route('/api/students', methods=['POST', 'OPTIONS'])
def create_student():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请求数据为空'
            }), 400
        
        # 生成学生ID
        last_student = Student.query.order_by(Student.id.desc()).first()
        if last_student and last_student.student_id:
            try:
                last_id = int(last_student.student_id[1:])
                new_id = f"S{last_id + 1:03d}"
            except:
                new_id = "S001"
        else:
            new_id = "S001"
        
        student = Student(
            name=data.get('name'),
            student_id=new_id,
            group_id=data.get('group_id'),
            total_score=data.get('total_score', 100)
        )
        
        db.session.add(student)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '学生创建成功',
            'student': student.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'创建学生失败: {str(e)}'
        }), 500

@app.route('/api/students/<int:student_id>', methods=['PUT', 'OPTIONS'])
def update_student(student_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        student = get_or_404(Student, student_id)
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请求数据为空'
            }), 400
        
        student.name = data.get('name', student.name)
        student.group_id = data.get('group_id', student.group_id)
        student.total_score = data.get('total_score', student.total_score)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '学生信息更新成功',
            'student': student.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新学生信息失败: {str(e)}'
        }), 500

@app.route('/api/students/<int:student_id>', methods=['DELETE', 'OPTIONS'])
def delete_student(student_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        student = get_or_404(Student, student_id)
        
        # 删除相关的评分记录
        ScoreRecord.query.filter_by(student_id=student_id).delete()
        
        db.session.delete(student)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '学生删除成功'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'删除学生失败: {str(e)}'
        }), 500

@app.route('/api/groups', methods=['GET', 'OPTIONS'])
def get_groups():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        groups = Group.query.all()
        return jsonify({
            'success': True,
            'groups': [group.to_dict() for group in groups]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取小组列表失败: {str(e)}'
        }), 500

@app.route('/api/groups', methods=['POST', 'OPTIONS'])
def create_group():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请求数据为空'
            }), 400
        
        name = data.get('name')
        if not name:
            return jsonify({
                'success': False,
                'message': '小组名称不能为空'
            }), 400
        
        group = Group(
            name=name,
            description=data.get('description', '学习小组')
        )
        
        db.session.add(group)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '小组创建成功',
            'group': group.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'创建小组失败: {str(e)}'
        }), 500

@app.route('/api/groups/<int:group_id>', methods=['PUT', 'OPTIONS'])
def update_group(group_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        group = get_or_404(Group, group_id)
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请求数据为空'
            }), 400
        
        name = data.get('name')
        if not name:
            return jsonify({
                'success': False,
                'message': '小组名称不能为空'
            }), 400
        
        group.name = name
        group.description = data.get('description', group.description)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '小组信息更新成功',
            'group': group.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新小组信息失败: {str(e)}'
        }), 500

@app.route('/api/groups/<int:group_id>', methods=['DELETE', 'OPTIONS'])
def delete_group(group_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        group = get_or_404(Group, group_id)
        
        # 将组内学生的group_id设为None
        for student in group.students:
            student.group_id = None
        
        db.session.delete(group)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '小组删除成功'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'删除小组失败: {str(e)}'
        }), 500

@app.route('/api/score_options', methods=['GET', 'OPTIONS'])
def get_score_options():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        score_options = ScoreOption.query.all()
        return jsonify({
            'success': True,
            'score_options': [option.to_dict() for option in score_options]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取评分选项失败: {str(e)}'
        }), 500

@app.route('/api/score_options', methods=['POST', 'OPTIONS'])
def create_score_option():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请求数据为空'
            }), 400
        
        score_option = ScoreOption(
            type=data.get('type'),
            value=data.get('value'),
            reason=data.get('reason')
        )
        db.session.add(score_option)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '评分选项创建成功',
            'score_option': score_option.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'创建评分选项失败: {str(e)}'
        }), 500

@app.route('/api/score_options/<int:option_id>', methods=['DELETE', 'OPTIONS'])
def delete_score_option(option_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        score_option = get_or_404(ScoreOption, option_id)
        db.session.delete(score_option)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '评分选项删除成功'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'删除评分选项失败: {str(e)}'
        }), 500

@app.route('/api/score_records', methods=['POST', 'OPTIONS'])
def create_score_record():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': '请求数据为空'
            }), 400
        
        student_id = data.get('student_id')
        score_option_id = data.get('score_option_id')
        notes = data.get('notes', '')
        
        # 获取评分选项
        score_option = get_or_404(ScoreOption, score_option_id)
        
        # 创建评分记录
        score_record = ScoreRecord(
            student_id=student_id,
            score_option_id=score_option_id,
            notes=notes
        )
        
        # 更新学生总分
        student = get_or_404(Student, student_id)
        if score_option.type == 'add':
            student.total_score += score_option.value
        else:
            student.total_score = max(0, student.total_score - score_option.value)  # 确保分数不为负
        
        db.session.add(score_record)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '评分记录创建成功',
            'score_record': score_record.to_dict(),
            'student': student.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'创建评分记录失败: {str(e)}'
        }), 500

@app.route('/api/score_records', methods=['GET', 'OPTIONS'])
def get_score_records():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        score_records = ScoreRecord.query.order_by(ScoreRecord.created_at.desc()).all()
        return jsonify({
            'success': True,
            'score_records': [record.to_dict() for record in score_records]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取评分记录失败: {str(e)}'
        }), 500

@app.route('/api/groups/auto_assign', methods=['POST', 'OPTIONS'])
def auto_assign_students():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        # 获取所有未分组的学生
        unassigned_students = Student.query.filter_by(group_id=None).all()
        groups = Group.query.all()
        
        if not groups:
            return jsonify({
                'success': False,
                'message': '没有可用的小组'
            }), 400
        
        # 随机分配学生到小组
        for i, student in enumerate(unassigned_students):
            group = groups[i % len(groups)]
            student.group_id = group.id
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'成功分配 {len(unassigned_students)} 名学生到各小组',
            'assigned_count': len(unassigned_students)
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'自动分配失败: {str(e)}'
        }), 500

# 错误处理
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'message': '资源未找到'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'message': '服务器内部错误'
    }), 500

# 🔧 修复9: 改进的启动逻辑
if __name__ == '__main__':
    print("=" * 60)
    print("🎉 班级优化大师服务器启动完成！")
    print(f"📊 环境: {'Deta' if 'DETA_RUNTIME' in os.environ else 'Development'}")
    print(f"📍 本地访问: http://localhost:5000")
    print(f"📍 API测试: http://localhost:5000/api/test")
    print(f"📍 健康检查: http://localhost:5000/api/health")
    print(f"📍 调试信息: http://localhost:5000/api/debug")
    print("💡 按 Ctrl+C 停止服务器")
    print("=" * 60)
    
    try:
        port = int(os.environ.get("PORT", 5000))
        debug = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
        app.run(host='0.0.0.0', port=port, debug=debug, use_reloader=False)
    except KeyboardInterrupt:
        print("\n👋 服务器已停止")
    except Exception as e:
        print(f"❌ 服务器启动失败: {e}")
        traceback.print_exc()
        input("按回车键退出...")