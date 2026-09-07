from __future__ import annotations

import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'src'
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flask_jwt_extended import create_access_token

from app import create_app, db
from app.models import Achievement, AuditLog, Class, User


class RouteTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app('testing')
        self.app.config.update(
            SQLALCHEMY_DATABASE_URI=f"sqlite:///{Path(self.temp_dir.name) / 'test.db'}",
            UPLOAD_FOLDER=str(Path(self.temp_dir.name) / 'uploads'),
            JWT_SECRET_KEY='test-jwt-secret',
            SECRET_KEY='test-secret',
            TESTING=True,
        )
        os.makedirs(self.app.config['UPLOAD_FOLDER'], exist_ok=True)

        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        self._seed_data()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
        self.temp_dir.cleanup()

    def _seed_data(self):
        self.cls = Class(
            class_name='2024级1班',
            college='信息网络安全学院',
            grade='2024',
            major='网络安全'
        )
        db.session.add(self.cls)
        db.session.flush()

        self.admin = self._create_user('admin', '管理员', 'admin')
        self.leader = self._create_user('leader001', '张队长', 'team_leader')
        self.student = self._create_user('20240001', '张三', 'student', self.cls.class_id)

        self.achievement = Achievement(
            title='测试成果',
            type='paper',
            level='school',
            award_date=datetime(2024, 1, 1).date(),
            class_id=self.cls.class_id,
            leader_id=self.leader.user_id,
            submitter_id=self.student.user_id,
            status='returned',
            evidence_files=['/uploads/test.pdf'],
            members=['张三']
        )
        db.session.add(self.achievement)
        db.session.flush()

        old_log = AuditLog(
            achievement_id=self.achievement.achievement_id,
            auditor_id=self.leader.user_id,
            action='return',
            comment='旧意见',
            audit_time=datetime(2024, 1, 1, 10, 0, 0)
        )
        new_log = AuditLog(
            achievement_id=self.achievement.achievement_id,
            auditor_id=self.leader.user_id,
            action='return',
            comment='最新意见',
            audit_time=datetime(2024, 1, 2, 10, 0, 0)
        )
        db.session.add_all([old_log, new_log])
        db.session.commit()

        self.admin_token = create_access_token(identity=self.admin.user_id)
        self.leader_token = create_access_token(identity=self.leader.user_id)
        self.student_token = create_access_token(identity=self.student.user_id)

    def _create_user(self, username, name, role, class_id=None):
        user = User(username=username, name=name, role=role, class_id=class_id)
        user.set_password('password123')
        db.session.add(user)
        db.session.flush()
        return user

    def _auth_headers(self, token):
        return {'Authorization': f'Bearer {token}'}

    def test_student_draft_save_accepts_missing_award_date(self):
        response = self.client.post(
            '/api/student/achievements',
            json={'is_draft': True},
            headers=self._auth_headers(self.student_token)
        )

        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertEqual(payload['achievement']['status'], 'draft')
        self.assertEqual(payload['achievement']['type'], 'paper')
        self.assertEqual(payload['achievement']['level'], 'school')
        self.assertTrue(payload['achievement']['award_date'])

    def test_student_latest_audit_comment(self):
        response = self.client.get(
            '/api/student/achievements',
            query_string={'achievement_id': self.achievement.achievement_id},
            headers=self._auth_headers(self.student_token)
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload['achievements'][0]['comment'], '最新意见')

    def test_admin_classes_include_student_count_and_update_grade_major(self):
        response = self.client.get(
            '/api/admin/classes',
            headers=self._auth_headers(self.admin_token)
        )

        self.assertEqual(response.status_code, 200)
        classes = response.get_json()['classes']
        class_item = next(item for item in classes if item['class_id'] == self.cls.class_id)
        self.assertEqual(class_item['student_count'], 1)

        update_response = self.client.put(
            f'/api/admin/classes/{self.cls.class_id}',
            json={'grade': '2025', 'major': '密码科学'},
            headers=self._auth_headers(self.admin_token)
        )

        self.assertEqual(update_response.status_code, 200)
        updated = update_response.get_json()['class']
        self.assertEqual(updated['grade'], '2025')
        self.assertEqual(updated['major'], '密码科学')

    def test_leader_update_route_accepts_frontend_path(self):
        response = self.client.put(
            f'/api/leader/achievements/{self.achievement.achievement_id}',
            json={'level': 'national', 'remarks': '已补充备注', 'is_public': True},
            headers=self._auth_headers(self.leader_token)
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload['achievement']['level'], 'national')
        self.assertTrue(payload['achievement']['is_public'])
        self.assertEqual(payload['achievement']['remarks'], '已补充备注')

    def test_export_endpoints_return_excel(self):
        cases = [
            ('/api/admin/export', self.admin_token, {'type': 'all'}),
            ('/api/leader/export', self.leader_token, {'achievement_ids': self.achievement.achievement_id}),
            ('/api/student/export', self.student_token, {}),
        ]

        for endpoint, token, params in cases:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(
                    endpoint,
                    query_string=params,
                    headers=self._auth_headers(token)
                )

                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.data.startswith(b'PK'))


if __name__ == '__main__':
    unittest.main()
