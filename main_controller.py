import os
import string
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
import openai
import re, json

import updated_llm_workflow
from mongodb_service import MongoDBService

app = Flask(__name__)
CORS(app)

mongodb_service_inst = MongoDBService()

@app.route('/addPatient', methods=['POST'])
def add_patient_controller():
    patient_data = request.json
    patient_id = patient_data['patientId'] if 'patientId' in patient_data and patient_data['patientId'] else str(uuid.uuid4())
    try:
        mongodb_service_inst.add_patient(patient_id, patient_data)
        return jsonify({'patient_id': patient_id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/getPatient', methods=['GET'])
def get_patient_controller():
    try:
        patient_id = request.args.get('patient_id')
        patient_details = mongodb_service_inst.get_patient(patient_id)
        return jsonify(patient_details)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/getAllPatients', methods=['GET'])
def get_available_patient_controller():
    try:
        patient_details = mongodb_service_inst.get_available_patients()
        return jsonify(patient_details)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/updatePatient', methods=['POST'])
def update_patient_controller():
    try:
        patient_id = request.args.get('patient_id')
        patient_details = request.json
        mongodb_service_inst.update_patient(patient_id, patient_details)
        return jsonify({'status': 'OK'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/addHistory', methods=['POST'])
def add_history_controller():
    try:
        request_body = request.json
        mongodb_service_inst.add_chat_history(request_body['patientId'], request_body['message'], request_body['participant'],
                                              request_body['currentTopics'])
        return {'success': True}
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/getChatHistory', methods=['GET'])
def get_chat_history_controller():
    try:
        patient_id = request.args.get('patient_id')
        participant = request.args.get('participant')
        topic = request.args.get('topic')
        num_messages = int(request.args.get('num_messages', 10))
        chat_history = mongodb_service_inst.get_chat_history(patient_id, participant, topic, num_messages)
        messages = []
        for chat in chat_history:
            messages.append(chat['message']['message'])
        return jsonify({'messages': messages})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/getPatientPersona', methods=['GET'])
def get_patient_persona_controller():
    try:
        patient_id = request.args.get('patient_id')
        patient_details = mongodb_service_inst.get_patient(patient_id)
        generate_persona = request.args.get('generatePersona', False, type=bool)
        if generate_persona:
            patient_persona: updated_llm_workflow.PatientPersonaOutput = updated_llm_workflow.get_patient_persona(patient_details)
            return jsonify({'patientPersona': patient_persona.patient_persona, 'diagnosisDetails': patient_persona.diagnosis_details})

        patient_persona_details = patient_details['patientDetails'] if 'patientDetails' in patient_details else ''
        diagnosis_details = patient_details['diagnosisDetails'] if 'diagnosisDetails' in patient_details else ''
        return jsonify({'patientPersona': patient_persona_details, 'diagnosisDetails': diagnosis_details})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/savePatientPersona', methods=['POST'])
def save_patient_persona_controller():
    request_body = request.json
    patient_id = request_body['patientId']
    update_details = {
        'patientDetails':   request_body['patientDetails'],
        'diagnosisDetails': request_body['diagnosisDetails']
        }
    mongodb_service_inst.update_patient(patient_id, update_details)
    return {'success': True}

@app.route('/compilePatientContext', methods=['GET'])
def compile_patient_context_api():
    try:
        patient_id = request.args.get('patient_id')
        participant = request.args.get('participant')
        topic = request.args.get('topic')
        response = updated_llm_workflow.compile_patient_context(patient_id, participant, topic)
        return jsonify({'context': response.patient_context})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/predictWordsV2', methods=['POST'])
def predict_next_word_v2():
    request_data = request.json
    prefix = request_data['message'] if 'message' in request_data else ''
    patient_id = request_data['patientId'] if 'patientId' in request_data else 'f1833e58-c9bd-42d6-a6a1-ac91fbb6ce11'
    participant = request_data['participant'] if 'participant' in request_data else 'doctor'
    current_topics = request_data['currentTopics'] if 'currentTopics' in request_data else ['treatment', 'recovery', 'pain']
    # current_topics = ','.join(current_topics)
    try:
        output = updated_llm_workflow.predict_next_word(patient_id, participant, current_topics, prefix)
        return jsonify({'word_suggestions': output.word_predictions})
    except Exception as e:
        print(f'failed to fetch word predictions using LLM: {e}')
        return jsonify({'word_suggestions': []})

@app.route('/predictSentenceV2', methods=['POST'])
def predict_sentence_api_v2():
    try:
        request_data = request.json
        message = request_data['message'] if 'message' in request_data else ''
        patient_id = request_data['patientId'] if 'patientId' in request_data else 'f1833e58-c9bd-42d6-a6a1-ac91fbb6ce11'
        participant = request_data['participant'] if 'participant' in request_data else 'doctor'
        current_topics = request_data['currentTopics'] if 'currentTopics' in request_data else ['treatment', 'recovery', 'pain']
        output = updated_llm_workflow.predict_next_sentences(patient_id, participant, current_topics, message)
        return jsonify({'sentence_predictions': output.sentence_predictions})
    except Exception as e:
        return jsonify({'error': str(e)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)
