import os
import time

import pymongo

from constants import DATABASE_NAME, PATIENT_TABLE, CHAT_HISTORY_TABLE

class MongoDBService:

    def __init__(self):
        mongo_url = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
        print('connecting to mongo on: ', mongo_url)
        self.mongo_client = pymongo.MongoClient(mongo_url)
        self.mongodb = self.mongo_client[DATABASE_NAME]

    def add_patient(self, patient_id, patient_details):
        patient_details['_id'] = patient_id
        insert_result = self.mongodb[PATIENT_TABLE].insert_one(patient_details)
        if insert_result.inserted_id is None:
            raise Exception(f'failed to insert patient details with patient id: {patient_id}')

    def get_patient(self, patient_id, patient_query=None):
        if patient_query is None:
            patient_query = {}
        patient_query['_id'] = patient_id
        patient = self.mongodb[PATIENT_TABLE].find_one(patient_query)
        if patient is None:
            raise Exception(f'No patient found with id {patient_id}')
        return patient

    def get_available_patients(self):
        patients = self.mongodb[PATIENT_TABLE].find()
        print(patients)
        if patients is None:
            return []
        response = []
        for patient in patients:
            response.append({
                'patientName': patient['name'],
                'patientId':   patient['_id']
                })
        return response

    def update_patient(self, patient_id, update_patient_details):
        patient_query = {'_id': patient_id}
        update_values = {"$set": update_patient_details}
        update_result = self.mongodb[PATIENT_TABLE].update_one(patient_query, update_values)
        if update_result.matched_count == 0:
            raise Exception(f'No patient found with id {patient_id}')
        # if update_result.modified_count == 0:
        #     raise Exception(f'No fields updated for patient with id {patient_id}')

    def add_chat_messages(self, patient_id, messages):
        message_docs = []
        for message in messages:
            message_docs.append({'patient_id': patient_id, 'message': message, 'timestamp': int(time.time())})
        self.mongodb[CHAT_HISTORY_TABLE].insert_many(message_docs)

    def add_chat_history(self, patient_id, message: dict, participant, topic):
        try:
            message_doc = {'patient_id': patient_id, 'message': message, 'timestamp': int(time.time()), 'participant': participant, 'topic': topic}
            result = self.mongodb[CHAT_HISTORY_TABLE].insert_one(message_doc)
            return result
        except Exception as e:
            raise e

    def get_chat_history(self, patient_id, participant, topic, num_messages=1):
        chat_query = {'patient_id': patient_id, 'participant': participant, 'topic': topic}
        return self.mongodb[CHAT_HISTORY_TABLE].find(chat_query).limit(num_messages)

    def get_chat_messages(self, condition):
        return self.mongodb[CHAT_HISTORY_TABLE].find_one(condition)
