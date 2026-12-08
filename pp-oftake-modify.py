import os
import configparser
import json
from datetime import datetime, timedelta

import ssl
from requests.adapters import HTTPAdapter
from urllib3 import PoolManager
from enum import Enum
from requests import Session
from requests.exceptions import RequestException

import sys
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import Qt
from model import OfftakePoint, get_session

# Configuration
DB_HOST = os.getenv('DB_HOST', '192.168.7.73')
DB_USER = os.getenv('DB_USER', 'vajnar')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'AldebaraN7#')
DB_NAME = os.getenv('DB_NAME', 'pp_offtake')

# To dobimo iz plinovodov konfiguracijo odjemnega mesta. Mi bomo morali to spremeniti in poslati nazaj.
sample_payload =  {
      'IsActive': True,
      'OfftakePointCode': '1-pc',
      'CityGateCode': '2904003',
      'Status': 1,
      'LoadType': 4,
      'SupplierCode': '51X-PLMB----SI-M',
      'MeasurementDeviceMultiplier': 1.0,
      'YearlyOfftake': 299,
      'ValidFrom': '2026-01-01T00:00:00',
      'IsProtectedConsumer': False,
      'OfftakeKind': 11,
      'InterruptibleSupplyContract': False,
      'AlternativeEnergySource': False,
      'ProtectedUserConsumePart': 0.0,
      'CurrentOfftakePointStatus': 0,
      'Gs1': '383112410000004201',
      'Cdk': 2,
      'ConsumptionGroups': [
        {
          'GroupPart': 100.0,
          'SubGroup1': 0.0,
          'SubGroup2': 0.0,
          'SubGroup3': 0.0,
          'SubGroup4': 0.0,
          'SubGroup5': 0.0,
          'SubGroup6': 0.0,
          'ConsumptionGroup': 1
        }
      ]
    }

headers = {
        "Content-Type": "application/json",
        "Accept": "*/*",
        "Cache-Control": "no-cache",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "User-Agent": "PostmanRuntime/7.44.1"
    }

class OfftakePointStatus(Enum):
    NO_OFFTAKE = (1, 'NoOfftake')
    NOT_DAILY_MEASURED = (2, 'NotDailyMeasured')
    DAILY_MEASURED = (3, 'DailyMeasured')

    @property
    def code(self):
        return self.value[0]

    @property
    def label(self):
        return self.value[1]

    @classmethod
    def from_value(cls, value):
        for status in cls:
            if value == status.code or value == str(status.code) or value == status.label:
                return status
        return cls.NO_OFFTAKE

class OfftakePointLoadType(Enum):
    COOKING = (1, 'Cooking')
    HOT_WATER = (2, 'HotWater')
    HEATING_SINGLE_HOME = (3, 'HeatingSingleHome')
    HEATING_APPARTMENT_BLOCK = (4, 'HeatingAppartmentBlock')
    COMMERCIAL = (5, 'Commercial')
    TECHNICAL = (6, 'Technical')
    HEATING_WITHOUT_COOKING_AND_HOT_WATER = (7, 'HeatingWithoutCookingAndHotWater')
    UNKNOWN = (8, 'Unknown')

    @property
    def code(self):
        return self.value[0]

    @property
    def label(self):
        return self.value[1]

    @classmethod
    def from_value(cls, value):
        for load_type in cls:
            if value == load_type.code or value == str(load_type.code) or value == load_type.label:
                return load_type
        return cls.UNKNOWN

class OfftakeKind(Enum):
    NONE = (None, 'None')
    HOUSEHOLD_INDIVIDUAL = (1, 'HouseholdIndividual')
    HOUSEHOLD_COMMON = (2, 'HouseholdCommon')
    SOCIAL_SERVICE_TYPE_3 = (3, 'SocialServiceType3')
    SOCIAL_SERVICE_TYPE_4 = (4, 'SocialServiceType4')
    SOCIAL_SERVICE_TYPE_5 = (5, 'SocialServiceType5')
    SOCIAL_SERVICE_TYPE_6 = (6, 'SocialServiceType6')
    SOCIAL_SERVICE_TYPE_7 = (7, 'SocialServiceType7')
    KINDERGARTEN_SCHOOL = (8, 'KindergartenSchool')
    HEAT_DISTRIBUTION = (9, 'HeatDistribution')
    BUSINESS_CONSUMPTION = (10, 'BusinessConsumption')
    INDUSTRY_CONSUMPTION = (11, 'IndustryConsumption')
    POWER_PLANT = (12, 'PowerPlant')

    @property
    def code(self):
        return self.value[0]

    @property
    def label(self):
        return self.value[1]

    @classmethod
    def from_value(cls, value):
        for offtake_kind in cls:
            if value == offtake_kind.code or value == str(offtake_kind.code) or value == offtake_kind.label:
                return offtake_kind
        return cls.NONE

class CurrentOfftakePointStatus(Enum):
    NONE = (0, 'None')
    CALL_UNCONFIRMED = (1, 'CallUnconfirmed')
    CALL_CONFIRMED = (2, 'CallConfirmed')
    DISCONNECTED = (3, 'Disconnected')

    @property
    def code(self):
        return self.value[0]

    @property
    def label(self):
        return self.value[1]

    @classmethod
    def from_value(cls, value):
        for status in cls:
            if value == status.code or value == str(status.code) or value == status.label:
                return status
        return cls.NONE

class OfftakePointCdk(Enum):
    CDK_1 = (1, 'Cdk1')
    CDK_2 = (2, 'Cdk2')
    CDK_3 = (3, 'Cdk3')
    CDK_4 = (4, 'Cdk4')
    CDK_5 = (5, 'Cdk5')
    CDK_6 = (6, 'Cdk6')
    CDK_7 = (7, 'Cdk7')
    CDK_8 = (8, 'Cdk8')
    CDK_9 = (9, 'Cdk9')
    CDK_10 = (10, 'Cdk10')
    CDK_11 = (11, 'Cdk11')
    CDK_12 = (12, 'Cdk12')
    CDK_13 = (13, 'Cdk13')
    CDK_14 = (14, 'Cdk14')
    CDK_15 = (15, 'Cdk15')

    @property
    def code(self):
        return self.value[0]

    @property
    def label(self):
        return self.value[1]

    @classmethod
    def from_value(cls, value):
        for cdk in cls:
            if value == cdk.code or value == str(cdk.code) or value == cdk.label:
                return cdk
        return cls.CDK_1


def make_add_payload(payload):
    enum_fields = {
        'Status': OfftakePointStatus,
        'LoadType': OfftakePointLoadType,
        'OfftakeKind': OfftakeKind,
        'CurrentOfftakePointStatus': CurrentOfftakePointStatus,
        'Cdk': OfftakePointCdk,
    }
    result = {}
    for key, value in payload.items():
        if key == 'Name':
            continue
        if key in enum_fields:
            value = enum_fields[key].from_value(value).label
        elif key == 'ConsumptionGroups':
            groups = []
            group_fields = {'groupPart', 'subGroup1', 'subGroup2', 'subGroup3',
                            'subGroup4', 'subGroup5', 'subGroup6', 'consumptionGroup'}
            group_types = ['None', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N']
            for group in value:
                if not isinstance(group, dict):
                    raise ValueError('Each consumption group must be a JSON object.')
                converted = {}
                for group_key, group_value in group.items():
                    if not isinstance(group_key, str) or not group_key:
                        raise ValueError('Consumption group field names must be nonempty strings.')
                    field = group_key[0].lower() + group_key[1:]
                    if field not in group_fields:
                        raise ValueError(f'Unknown consumption group field: {group_key}')
                    if field == 'consumptionGroup':
                        if isinstance(group_value, int) and not isinstance(group_value, bool) and 0 <= group_value < len(group_types):
                            group_value = group_types[group_value]
                        elif group_value not in group_types:
                            raise ValueError('ConsumptionGroup must be a valid group code or name.')
                    converted[field] = group_value
                groups.append(converted)
            value = groups
        result[key[0].lower() + key[1:]] = value
    return result


class MainWindow(QMainWindow):
    EDITABLE_PARAMETERS = (
        'Name',
        'IsActive',
        'OfftakePointCode',
        'CityGateCode',
        'Status',
        'LoadType',
        'SupplierCode',
        'MeasurementDeviceMultiplier',
        'YearlyOfftake',
        'ValidFrom',
        'IsProtectedConsumer',
        'OfftakeKind',
        'InterruptibleSupplyContract',
        'AlternativeEnergySource',
        'ProtectedUserConsumePart',
        'CurrentOfftakePointStatus',
        'Gs1',
        'Cdk',
        'ConsumptionGroups',
    )
    BOOLEAN_PARAMETERS = {
        'IsActive',
        'IsProtectedConsumer',
        'InterruptibleSupplyContract',
        'AlternativeEnergySource',
    }
    INTEGER_PARAMETERS = {
        'Status',
        'LoadType',
        'YearlyOfftake',
        'OfftakeKind',
        'CurrentOfftakePointStatus',
        'Cdk',
    }
    FLOAT_PARAMETERS = {
        'MeasurementDeviceMultiplier',
        'ProtectedUserConsumePart',
    }
    OPTIONAL_PARAMETERS = {
        'SupplierCode',
        'YearlyOfftake',
        'ValidFrom',
        'OfftakeKind',
        'MeasurementDeviceMultiplier',
        'ProtectedUserConsumePart',
        'CurrentOfftakePointStatus',
        'Gs1',
        'Cdk',
    }

    # TODO: pohendli errorje pri submit, cdk zakaj ne vpise??, 
    def __init__(self, offtake_points):
        super().__init__()

        self.setWindowTitle("Offtake Point Configuration")
        self.setGeometry(100, 100, 1100, 700)
        self.offtake_points = offtake_points

        self.point_list = QListWidget()
        self.point_list.setMinimumWidth(280)
        self.point_list.currentItemChanged.connect(self.show_point)

        list_panel = QWidget()
        list_layout = QVBoxLayout(list_panel)
        list_layout.addWidget(QLabel("Offtake points"))
        self.point_search = QLineEdit()
        self.point_search.setPlaceholderText('Search offtake points')
        self.point_search.textChanged.connect(self.filter_offtake_points)
        list_layout.addWidget(self.point_search)
        self.reload_button = QPushButton('Reload')
        self.reload_button.clicked.connect(self.reload_offtake_points_api)
        self.reload_button_db = QPushButton('Reload from DB')
        self.reload_button_db.clicked.connect(self.reload_offtake_points)
        self.new_button = QPushButton('New offtake point')
        self.new_button.clicked.connect(self.new_offtake_point)
        list_layout.addWidget(self.new_button)
        list_layout.addWidget(self.reload_button)
        list_layout.addWidget(self.reload_button_db)
        list_layout.addWidget(self.point_list)

        self.selected_point_label = QLabel("Select an offtake point")
        self.selected_point_label.setStyleSheet("font-size: 16px; font-weight: bold;")

        self.parameters_form = QFormLayout()
        self.parameters_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.parameter_editors = {}
        parameters_widget = QWidget()
        parameters_widget.setLayout(self.parameters_form)

        parameters_scroll = QScrollArea()
        parameters_scroll.setWidgetResizable(True)
        parameters_scroll.setWidget(parameters_widget)

        details_panel = QWidget()
        details_layout = QVBoxLayout(details_panel)
        details_layout.addWidget(self.selected_point_label)
        details_layout.addWidget(parameters_scroll)
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        self.ok_button = QPushButton('OK')
        self.ok_button.clicked.connect(self.save_selected_point)
        button_layout.addWidget(self.ok_button)
        self.submit_button = QPushButton('Submit')
        self.submit_button.clicked.connect(self.submit_selected_point)
        button_layout.addWidget(self.submit_button)
        self.add_button = QPushButton('Add')
        self.add_button.clicked.connect(self.add_offtake_point)
        self.add_button.hide()
        button_layout.addWidget(self.add_button)
        details_layout.addLayout(button_layout)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(list_panel)
        splitter.addWidget(details_panel)
        splitter.setStretchFactor(1, 1)

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.addWidget(splitter)
        self.setCentralWidget(container)

        self.populate_offtake_points(self.offtake_points)

    def populate_offtake_points(self, offtake_points):
        self.offtake_points = offtake_points
        self.point_list.clear()
        for point in self.offtake_points:
            code = point.get("OfftakePointCode") or point.get("Name") or "Unknown"
            item = QListWidgetItem(str(code))
            item.setData(Qt.ItemDataRole.UserRole, point)
            self.point_list.addItem(item)

        if self.point_list.count():
            self.point_list.setCurrentRow(0)
            self.filter_offtake_points(self.point_search.text())
        else:
            self.selected_point_label.setText("No offtake points found")

    def reload_offtake_points(self):
        db_session = get_session(host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME)
        try:
            points = db_session.query(OfftakePoint).order_by(OfftakePoint.offtake_point_code).all()
            offtake_points = []
            for point in points:
                payload = point.to_payload_dict()
                payload['Name'] = point.name
                offtake_points.append(payload)
        except Exception as error:
            QMessageBox.critical(self, 'Database reload failed', str(error))
            return
        finally:
            db_session.close()

        self.populate_offtake_points(offtake_points)

    def reload_offtake_points_api(self):
        session = PPSession(f'{baseUrl}/v1/PpWs/GetOfftakePointsConfigurationEis', cert_path)
        res = session.read_configuration()
        session.close()
    
        res = res.get("OfftakePoints", [])
        res = [point for point in res if point.get("CityGateCode") in [CityGate.ZIR.value, CityGate.ELB.value]]
        self.populate_offtake_points(res)

    def show_point(self, current, previous):
        del previous
        self.ok_button.show()
        self.submit_button.show()
        self.add_button.hide()
        if current is None:
            self.selected_point_label.setText("No matching offtake points")
            while self.parameters_form.rowCount():
                self.parameters_form.removeRow(0)
            self.parameter_editors.clear()
            return

        point = current.data(Qt.ItemDataRole.UserRole)
        code = point.get("OfftakePointCode") or point.get("Name") or "Unknown"
        self.selected_point_label.setText(f"Parameters: {code}")
        self.show_point_form(point)

    def show_point_form(self, point, new=False):
        while self.parameters_form.rowCount():
            self.parameters_form.removeRow(0)
        self.parameter_editors.clear()

        for parameter in self.EDITABLE_PARAMETERS:
            value = point.get(parameter)
            if parameter == 'Name':
                value = point.get('Name') or point.get('OfftakePointCode') or ('' if new else 'Unknown')

            if parameter in self.BOOLEAN_PARAMETERS:
                editor = QCheckBox()
                editor.setChecked(bool(value))
            elif parameter == 'Status':
                editor = QComboBox()
                for status in OfftakePointStatus:
                    editor.addItem(f'{status.code} = {status.label}', status.code)
                selected_status = OfftakePointStatus.from_value(value)
                editor.setCurrentIndex(editor.findData(selected_status.code))
            elif parameter == 'LoadType':
                editor = QComboBox()
                for load_type in OfftakePointLoadType:
                    editor.addItem(f'{load_type.code} = {load_type.label}', load_type.code)
                selected_load_type = OfftakePointLoadType.from_value(value)
                editor.setCurrentIndex(editor.findData(selected_load_type.code))
            elif parameter == 'OfftakeKind':
                editor = QComboBox()
                for offtake_kind in OfftakeKind:
                    label = (
                        offtake_kind.label
                        if offtake_kind.code is None
                        else f'{offtake_kind.code} = {offtake_kind.label}'
                    )
                    editor.addItem(label, offtake_kind.code)
                selected_offtake_kind = OfftakeKind.from_value(value)
                editor.setCurrentIndex(editor.findData(selected_offtake_kind.code))
            elif parameter == 'CurrentOfftakePointStatus':
                editor = QComboBox()
                for status in CurrentOfftakePointStatus:
                    editor.addItem(f'{status.code} = {status.label}', status.code)
                selected_status = CurrentOfftakePointStatus.from_value(value)
                editor.setCurrentIndex(editor.findData(selected_status.code))
            elif parameter == 'Cdk':
                editor = QComboBox()
                for cdk in OfftakePointCdk:
                    editor.addItem(f'{cdk.code} = {cdk.label}', cdk.code)
                selected_cdk = OfftakePointCdk.from_value(value)
                editor.setCurrentIndex(editor.findData(selected_cdk.code))
            elif parameter == 'ConsumptionGroups':
                editor = QPlainTextEdit()
                editor.setPlainText(json.dumps(value or [], indent=2, ensure_ascii=False))
                editor.setMaximumHeight(150)
            else:
                editor = QLineEdit('' if value is None else str(value))

            self.parameter_editors[parameter] = editor
            self.parameters_form.addRow(QLabel(parameter), editor)

    def new_offtake_point(self):
        self.point_list.setCurrentItem(None)
        self.selected_point_label.setText('New offtake point')
        self.show_point_form({'IsActive': True}, new=True)
        self.ok_button.hide()
        self.submit_button.hide()
        self.add_button.show()

    def add_offtake_point(self):
        try:
            payload = self.make_payload_from_editors()
            if not payload['SupplierCode']:
                raise ValueError('SupplierCode is required.')
            api_payload = make_add_payload(payload)
        except (ValueError, TypeError) as error:
            QMessageBox.warning(self, 'Invalid parameters', str(error))
            return

        try:
            with PPSession(f'{baseUrl}/v1/PpWs/AddOfftakePointsEis', cert_path) as session:
                response = session.add_configuration(api_payload)
            if not isinstance(response, dict) or not all(
                lower in response or upper in response
                for lower, upper in (('errors', 'Errors'), ('errorsEis', 'ErrorsEis'))
            ):
                raise ValueError('Unexpected API response.')
        except (RequestException, ValueError) as error:
            QMessageBox.critical(self, 'API addition failed', f'{error}\nCheck whether the point was added before retrying.')
            return

        errors = [response.get(key) for key in ('errors', 'Errors', 'errorsEis', 'ErrorsEis') if response.get(key)]
        if errors:
            QMessageBox.critical(self, 'API addition failed', json.dumps(errors, indent=2, ensure_ascii=False))
            return

        self.point_search.clear()
        item = QListWidgetItem(payload['OfftakePointCode'])
        item.setData(Qt.ItemDataRole.UserRole, payload)
        self.offtake_points.append(payload)
        self.point_list.addItem(item)
        self.point_list.setCurrentItem(item)

        db_session = None
        try:
            db_session = get_session(host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME)
            db_session.add(OfftakePoint.from_payload_dict(payload))
            db_session.commit()
        except Exception as error:
            if db_session is not None:
                db_session.rollback()
            QMessageBox.warning(self, 'Database save failed', f'Offtake point was added to the API but not saved to the database: {error}')
            return
        finally:
            if db_session is not None:
                db_session.close()
        QMessageBox.information(self, 'Added', 'Offtake point added to the API and database.')

    def filter_offtake_points(self, search_text):
        search_text = search_text.strip().casefold()
        current_item = self.point_list.currentItem()

        for index in range(self.point_list.count()):
            item = self.point_list.item(index)
            point = item.data(Qt.ItemDataRole.UserRole)
            searchable_text = ' '.join((
                str(point.get('OfftakePointCode') or ''),
                str(point.get('Name') or ''),
            )).casefold()
            item.setHidden(search_text not in searchable_text)

        if current_item is not None and current_item.isHidden():
            self.point_list.setCurrentItem(None)

        if self.point_list.currentItem() is None:
            for index in range(self.point_list.count()):
                item = self.point_list.item(index)
                if not item.isHidden():
                    self.point_list.setCurrentItem(item)
                    break

    def make_payload_from_editors(self):
        payload = {}
        for parameter, editor in self.parameter_editors.items():
            if parameter in self.BOOLEAN_PARAMETERS:
                value = editor.isChecked()
            elif parameter == 'Status':
                value = editor.currentData()
                if value is None:
                    raise ValueError('Status must be a valid OfftakePointStatus.')
            elif parameter == 'LoadType':
                value = editor.currentData()
                if value is None:
                    raise ValueError('LoadType must be a valid OfftakePointLoadType.')
            elif parameter == 'OfftakeKind':
                value = editor.currentData()
            elif parameter == 'CurrentOfftakePointStatus':
                value = editor.currentData()
            elif parameter == 'Cdk':
                value = editor.currentData()
            elif parameter == 'ConsumptionGroups':
                raw_value = editor.toPlainText().strip()
                value = json.loads(raw_value) if raw_value else []
                if not isinstance(value, list):
                    raise ValueError('ConsumptionGroups must be a JSON list.')
            else:
                raw_value = editor.text().strip()
                if not raw_value and parameter in self.OPTIONAL_PARAMETERS:
                    value = None
                elif parameter in self.INTEGER_PARAMETERS:
                    value = int(raw_value)
                elif parameter in self.FLOAT_PARAMETERS:
                    value = float(raw_value)
                elif parameter == 'ValidFrom':
                    value = datetime.fromisoformat(raw_value.replace('Z', '+00:00')).isoformat() if raw_value else None
                else:
                    value = raw_value
            payload[parameter] = value

        if not payload['Name'] or not payload['OfftakePointCode'] or not payload['CityGateCode']:
            raise ValueError('Name, OfftakePointCode, and CityGateCode are required.')

        return payload

    def submit_selected_point(self):
        payload = self.make_payload_from_editors()
        print("Payload to be sent to the API:", json.dumps(payload, indent=2, ensure_ascii=False))

        session = PPSession(f'{baseUrl}/v1/PpWs/ModifyOfftakePointsEis', cert_path)
        res = session.update_configuration([payload])
        session.close()
        print("Response from API:", json.dumps(res, indent=2, ensure_ascii=False))
        if res.get("Errors"):
            QMessageBox.critical(self, 'API submission failed', json.dumps(res.get("Errors"), indent=2, ensure_ascii=False))
        if res.get("ErrorsEis"):
            QMessageBox.critical(self, 'API submission failed', json.dumps(res.get("ErrorsEis"), indent=2, ensure_ascii=False))

    def save_selected_point(self):
        current_item = self.point_list.currentItem()
        if current_item is None:
            return

        selected_point = current_item.data(Qt.ItemDataRole.UserRole)
        old_code = selected_point.get('OfftakePointCode')
        payload = {}
        try:
            for parameter, editor in self.parameter_editors.items():
                if parameter in self.BOOLEAN_PARAMETERS:
                    value = editor.isChecked()
                elif parameter == 'Status':
                    value = editor.currentData()
                    if value is None:
                        raise ValueError('Status must be a valid OfftakePointStatus.')
                elif parameter == 'LoadType':
                    value = editor.currentData()
                    if value is None:
                        raise ValueError('LoadType must be a valid OfftakePointLoadType.')
                elif parameter == 'OfftakeKind':
                    value = editor.currentData()
                elif parameter == 'CurrentOfftakePointStatus':
                    value = editor.currentData()
                elif parameter == 'Cdk':
                    value = editor.currentData()
                elif parameter == 'ConsumptionGroups':
                    raw_value = editor.toPlainText().strip()
                    value = json.loads(raw_value) if raw_value else []
                    if not isinstance(value, list):
                        raise ValueError('ConsumptionGroups must be a JSON list.')
                else:
                    raw_value = editor.text().strip()
                    if not raw_value and parameter in self.OPTIONAL_PARAMETERS:
                        value = None
                    elif parameter in self.INTEGER_PARAMETERS:
                        value = int(raw_value)
                    elif parameter in self.FLOAT_PARAMETERS:
                        value = float(raw_value)
                    elif parameter == 'ValidFrom':
                        value = datetime.fromisoformat(raw_value.replace('Z', '+00:00')).isoformat() if raw_value else None
                    else:
                        value = raw_value
                payload[parameter] = value

            if not payload['Name'] or not payload['OfftakePointCode'] or not payload['CityGateCode']:
                raise ValueError('Name, OfftakePointCode, and CityGateCode are required.')
        except (ValueError, json.JSONDecodeError) as error:
            QMessageBox.warning(self, 'Invalid parameters', str(error))
            return

        db_session = get_session(host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME)
        try:
            point = db_session.query(OfftakePoint).filter_by(offtake_point_code=old_code).one()
            point.update_from_payload(payload)
            db_session.commit()
        except Exception as error:
            db_session.rollback()
            QMessageBox.critical(self, 'Database update failed', str(error))
            return
        finally:
            db_session.close()

        selected_point.update(payload)
        current_item.setText(payload['OfftakePointCode'])
        QMessageBox.information(self, 'Saved', 'Offtake point updated in the database.')

class AllocationQuerryOptions(Enum):
    DAILY = "IncludeDailyMeasured"
    NOT_DAILY = "IncludeNotDailyMeasured"
    NOT_DAILY_FOR = "IncludeNotDailyMeasuredForecastsOnly"

class CityGate(Enum):
    ZIR = "2904003"
    ELB = "2905004"
    
class UnsafeTLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = ssl.create_default_context()
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.set_ciphers("DEFAULT:@SECLEVEL=1")

        self.poolmanager = PoolManager(
            *args,
            ssl_context=ctx,
            **kwargs
        )

class PPSession(Session):
    def __init__(self, url, cert_path):
        super().__init__()
        self.url = url
        self.cert_path = cert_path

        self.mount('https://', UnsafeTLSAdapter())

    def read_allocation(self, option: AllocationQuerryOptions, citygate: CityGate):
        selected_date = datetime.now().date()-timedelta(days=25)
        date_str = selected_date.strftime("%Y-%m-%d")
        payload = {
            "query": {
                "periodStart": f"{date_str}",
                "options": f"{option.value}",
            }
        }

        response = self.post(self.url, json=payload, headers=headers, cert=self.cert_path)
        if response.status_code != 200:
            raise Exception(f"Request failed with status code {response.status_code}: {response.text}")
        allocations = response.json().get("Allocations", [])
        return [
            allocation
            for allocation in allocations
            if allocation.get("CityGateCode") == citygate.value
        ]

    def read_configuration(self):
        payload = {
            "all": True,
        }

        response = self.post(self.url, json=payload, headers=headers, cert=self.cert_path)
        if response.status_code != 200:
            raise Exception(f"Request failed with status code {response.status_code}: {response.text}")
        offTakePoints = response.json().get("OffTakePoints", [])
        return response.json()

    def add_configuration(self, payload):
        payload = {"offtakePoints": [payload]}
        response = self.post(self.url, json=payload, headers=headers, cert=self.cert_path)
        response.raise_for_status()
        return response.json()

    def update_configuration(self, payload):
        payload = {"offtakePoints": payload}
        response = self.post(self.url, json=payload, headers=headers, cert=self.cert_path)
        if response.status_code != 200:
            raise Exception(f"Request failed with status code {response.status_code}: {response.text}")
        return response.json()
         


if __name__ == "__main__":
    config = configparser.ConfigParser()
    config.read('param.ini')

    okolje = config['API']['okolje']
    if okolje == 'TEST':
        baseUrl = config['API']['baseUrlTest']
    else:
        baseUrl = config['API']['baseUrl']

    cert_path = (
            config['CERT']['cert_file'],
            config['CERT']['key_file']
        )

    session = PPSession(f'{baseUrl}/v1/PpWs/GetOfftakePointsConfigurationEis', cert_path)
    res = session.read_configuration()
    session.close()

    res = res.get("OfftakePoints", [])
    res = [point for point in res if point.get("CityGateCode") in [CityGate.ZIR.value, CityGate.ELB.value]]
    if res:
        db_session = get_session(host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME)
        try:
            point_codes = [point['OfftakePointCode'] for point in res]
            existing_points = {
                point.offtake_point_code: point
                for point in db_session.query(OfftakePoint)
                .filter(OfftakePoint.offtake_point_code.in_(point_codes))
                .all()
            }

            for payload in res:
                point_code = payload['OfftakePointCode']
                point = existing_points.get(point_code)
                if point is None:
                    point = OfftakePoint.from_payload_dict(payload)
                    db_session.add(point)
                    existing_points[point_code] = point
                else:
                    point.update_from_payload(payload)

                payload.update(point.to_payload_dict())
                payload['Name'] = point.name

            db_session.commit()
        except Exception:
            db_session.rollback()
            raise
        finally:
            db_session.close()

    # session = PPSession(f'{baseUrl}/v1/PpWs/AddOfftakePointsEis', cert_path)
    # res = session.add_configuration(sample_payload)
    # session.close()
    # print(res)

    app = QApplication(sys.argv)
    window = MainWindow(res)
    window.show()
    sys.exit(app.exec())
