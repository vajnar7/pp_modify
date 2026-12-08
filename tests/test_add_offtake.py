import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'

from PySide6.QtWidgets import QApplication, QMessageBox
from requests.exceptions import ConnectionError


spec = importlib.util.spec_from_file_location('offtake_app', Path(__file__).resolve().parents[1] / 'pp-oftake-modify.py')
app_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_module)
app_module.baseUrl = 'https://example.test'
app_module.cert_path = ('cert', 'key')


class AddOfftakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = app_module.MainWindow([{
            'Name': 'Existing', 'OfftakePointCode': 'existing', 'CityGateCode': 'gate'
        }])
        self.window.new_button.click()
        self.window.parameter_editors['Name'].setText('New point')
        self.window.parameter_editors['OfftakePointCode'].setText('new')
        self.window.parameter_editors['CityGateCode'].setText('gate')
        self.window.parameter_editors['SupplierCode'].setText('supplier')
        self.window.parameter_editors['ConsumptionGroups'].setPlainText(
            '[{"GroupPart": 100, "ConsumptionGroup": 1}]'
        )

    def tearDown(self):
        self.window.close()

    def test_add_sends_schema_payload_and_saves(self):
        api = MagicMock()
        api.__enter__.return_value = api
        api.add_configuration.return_value = {'errors': [], 'errorsEis': []}
        db = MagicMock()
        with patch.object(app_module, 'PPSession', return_value=api) as session, \
             patch.object(app_module, 'get_session', return_value=db), \
             patch.object(QMessageBox, 'information') as info:
            self.window.add_button.click()
        session.assert_called_once_with('https://example.test/v1/PpWs/AddOfftakePointsEis', ('cert', 'key'))
        payload = api.add_configuration.call_args.args[0]
        self.assertNotIn('name', payload)
        self.assertEqual(payload['offtakePointCode'], 'new')
        self.assertEqual(payload['status'], 'NoOfftake')
        self.assertEqual(payload['consumptionGroups'], [{'groupPart': 100, 'consumptionGroup': 'A'}])
        db.add.assert_called_once()
        self.assertEqual(db.add.call_args.args[0].name, 'New point')
        db.commit.assert_called_once()
        info.assert_called_once()
        self.assertEqual(self.window.point_list.currentItem().text(), 'new')
        self.assertTrue(self.window.add_button.isHidden())

    def test_validation_does_not_send_request(self):
        self.window.parameter_editors['SupplierCode'].clear()
        with patch.object(app_module, 'PPSession') as session, patch.object(QMessageBox, 'warning') as warning:
            self.window.add_button.click()
        session.assert_not_called()
        warning.assert_called_once()

    def test_invalid_consumption_group_does_not_send_request(self):
        self.window.parameter_editors['ConsumptionGroups'].setPlainText('[{"ConsumptionGroup": 99}]')
        with patch.object(app_module, 'PPSession') as session, patch.object(QMessageBox, 'warning') as warning:
            self.window.add_button.click()
        session.assert_not_called()
        warning.assert_called_once()

    def test_selecting_existing_point_leaves_add_mode(self):
        self.window.point_list.setCurrentRow(0)
        self.assertTrue(self.window.add_button.isHidden())
        self.assertEqual(self.window.parameter_editors['OfftakePointCode'].text(), 'existing')

    def test_errors_do_not_create_local_point(self):
        for response in ({'Errors': [], 'ErrorsEis': ['rejected']}, {'errors': []}):
            with self.subTest(response=response):
                api = MagicMock()
                api.__enter__.return_value = api
                api.add_configuration.return_value = response
                with patch.object(app_module, 'PPSession', return_value=api), \
                     patch.object(app_module, 'get_session') as db, \
                     patch.object(QMessageBox, 'critical') as critical:
                    self.window.add_button.click()
                db.assert_not_called()
                critical.assert_called_once()
                self.assertEqual(self.window.point_list.count(), 1)

    def test_network_and_database_failures_are_reported(self):
        api = MagicMock()
        api.__enter__.return_value = api
        api.add_configuration.side_effect = ConnectionError('offline')
        with patch.object(app_module, 'PPSession', return_value=api), \
             patch.object(QMessageBox, 'critical') as critical:
            self.window.add_button.click()
        critical.assert_called_once()
        self.assertEqual(self.window.point_list.count(), 1)

        api.add_configuration.side_effect = None
        api.add_configuration.return_value = {'Errors': [], 'ErrorsEis': []}
        db = MagicMock()
        db.commit.side_effect = RuntimeError('database unavailable')
        with patch.object(app_module, 'PPSession', return_value=api), \
             patch.object(app_module, 'get_session', return_value=db), \
             patch.object(QMessageBox, 'warning') as warning:
            self.window.add_button.click()
        db.rollback.assert_called_once()
        warning.assert_called_once()
        self.assertIn('added to the API', warning.call_args.args[2])
        self.assertEqual(self.window.point_list.count(), 2)

    def test_request_wrapper(self):
        session = app_module.PPSession('https://example.test/add', ('cert', 'key'))
        response = MagicMock()
        response.json.return_value = {'errors': [], 'errorsEis': []}
        with patch.object(session, 'post', return_value=response) as post:
            session.add_configuration({'offtakePointCode': 'new'})
        self.assertEqual(post.call_args.kwargs['json'], {'offtakePoints': [{'offtakePointCode': 'new'}]})
        response.raise_for_status.assert_called_once()


if __name__ == '__main__':
    unittest.main()
