import json
import os

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import SystemMessagePromptTemplate, HumanMessagePromptTemplate, ChatPromptTemplate
from pydantic import Field, BaseModel

import constants
import mongodb_service
from mongodb_service import MongoDBService
from langchain_openai import ChatOpenAI, OpenAI

class CompilePatientContextOutput(BaseModel):
    patient_context: str = Field(description="A brief paragraph describing the patient’s details based on given context information")

class WordPredictionOutput(BaseModel):
    word_predictions: list[str] = Field(description="A list of next words predicted by the patient")

class SentencePredictionOutput(BaseModel):
    sentence_predictions: list[str] = Field(description='list of sentences predicted by the patient.')

class PatientPersonaOutput(BaseModel):
    patient_persona: str = Field(description="A brief summary describing the patient’s background, daily life, support system, and personal goals ")
    diagnosis_details: str = Field(description="A summary of the patient’s medical condition, symptoms, treatments, prognosis, and key care consideration")

mongodb_service_inst = MongoDBService()
api_key = os.getenv('OPENAI_API_KEY') or constants.OPEN_AI_DEFAULT_API_KEY
chat_model = ChatOpenAI(api_key=api_key, model='gpt-4o')

COMPILE_PATIENT_CONTEXT_SYSTEM_PROMPT_TEMPLATE = '''
You are a medical assistant helping a nonverbal patient communicate.
'''
COMPILE_PATIENT_CONTEXT_HUMAN_PROMPT_TEMPLATE = '''
Summarize the current situation based on the following inputs.  
Only return a short paragraph. Do not include any explanation or commentary.

Patient Profile:
{patient_profile}

Recent Dialogue:
{recent_dialogue}

Audience: {audience}  
Topic: {topic}
'''

WORD_PREDICTION_SYSTEM_PROMPT_TEMPLATE = '''You specialize in next-token prediction. 
Given a context or prefix, you can accurately complete the text or predict the most likely next word or phrase.'''

WORD_PREDICTION_HUMAN_PROMPT_TEMPLATE = '''
You are helping a nonverbal patient {prefix}. 
- If the characters are empty, predict a new whole word or phrase
- If the patient has typed partial word, complete the word or phrase appropriately
- Leverage the previous words in the sentence for context.
 
Additionally, use the information below to predict 5 likely words or short phrases they might be trying to type.  

Return only a numbered list. Do not include explanations or commentary.

Context:
{context_summary}
Audience: {audience}
Topic: {topic}
'''

SENTENCE_PREDICTION_SYSTEM_PROMPT_TEMPLATE = '''You are an expert in contextual sentence prediction. 
Based on the provided text, you generate the most likely next full sentence that maintains coherence and intent.
'''

SENTENCE_PREDICTION_HUMAN_PROMPT_TEMPLATE = '''
You are speaking on behalf of a nonverbal patient.  
The patient has typed the following input:
"{prefix}"
- If the input is present, put best effort to complete it naturally and coherently.
- If the input is empty or missing, generate new sentences the patient might be trying to say

Follow the below guidelines to generate or complete 5 sentences  
- Speak in first person, naturally, and emotionally.  
- Each sentence must be relevant to the audience and topic.  
- Do not include any explanation or reasoning.  
- Only return a numbered list of 5 full sentences.

Additionally, use the below information to help in sentence completion or generation as required.
Context:
{context_summary}
Audience: {audience}
Topic: {topic}
'''

def get_patient_persona(patient_details):
    patient_persona_system_template = '''
    You are a medical assistant that generates structured patient context summaries.
When provided with raw patient details, you must return a JSON object with exactly two keys:

patientPersona – a concise text summary (≤10 sentences) describing the patient’s identity, daily life, support system, lifestyle, and personal goals.

diagnosisDetails – a concise text summary (≤10 sentences) describing the patient’s medical condition, symptoms, treatments, prognosis, and key care considerations.

Guidelines:

Write in clear, professional, and empathetic language.

Do not copy raw text directly; rewrite into natural summaries.

Ensure both summaries are self-contained so they can provide context in future prompts.

Output only valid JSON, no additional text or explanations.
    '''

    patient_persona_system_prompt = SystemMessagePromptTemplate.from_template(patient_persona_system_template)

    patient_persona_info_prompt_template = '''Patient is details in JSON format is as follows: {patient_details}. '''
    patient_persona_info_prompt = SystemMessagePromptTemplate.from_template(patient_persona_info_prompt_template)

    prompt_messages = [patient_persona_system_prompt, patient_persona_info_prompt]
    chat_prompt = ChatPromptTemplate.from_messages(prompt_messages)
    formatted_chat_prompt = chat_prompt.format_prompt(patient_details=json.dumps(patient_details))
    output = chat_model.with_structured_output(PatientPersonaOutput).invoke(formatted_chat_prompt.to_messages())
    return output

def compile_patient_context(patient_id, participant, topic):
    patient_profile = build_patient_profile(patient_id)
    recent_dialogue = build_recent_dialogue(patient_id, participant, topic)
    system_prompt = SystemMessagePromptTemplate.from_template(COMPILE_PATIENT_CONTEXT_SYSTEM_PROMPT_TEMPLATE)
    human_message_prompt = HumanMessagePromptTemplate.from_template(COMPILE_PATIENT_CONTEXT_HUMAN_PROMPT_TEMPLATE)
    output_parser = PydanticOutputParser(pydantic_object=CompilePatientContextOutput)
    prompts = [system_prompt, human_message_prompt]
    chat_prompt = ChatPromptTemplate.from_messages(prompts)
    formatted_chat_prompt = chat_prompt.format_prompt(patient_profile=patient_profile, recent_dialogue = recent_dialogue, audience=participant, topic=topic)
    output = chat_model.with_structured_output(CompilePatientContextOutput).invoke(formatted_chat_prompt.to_messages())
    return output

def predict_next_word(patient_id, participant, topic, prefix):
    context_summary_output = compile_patient_context(patient_id, participant, topic)
    context_summary = context_summary_output.patient_context
    prefix_words = prefix.split(' ')
    prefix = f'who has typed the characters "{prefix_words[-1]}" and previous words are "{" ".join(prefix_words[:-1])}"' if len(prefix_words) > 0 else f'who is starting a new chat message'
    system_prompt = SystemMessagePromptTemplate.from_template(WORD_PREDICTION_SYSTEM_PROMPT_TEMPLATE)
    human_message_prompt = HumanMessagePromptTemplate.from_template(WORD_PREDICTION_HUMAN_PROMPT_TEMPLATE)
    prompts = [system_prompt, human_message_prompt]
    chat_prompt = ChatPromptTemplate.from_messages(prompts)
    formatted_chat_prompt = chat_prompt.format_prompt(prefix=prefix, context_summary=context_summary, audience=participant, topic=topic)
    output = chat_model.with_structured_output(WordPredictionOutput).invoke(formatted_chat_prompt.to_messages())
    return output

def predict_next_sentences(patient_id, participant, topic, prefix):
    context_summary_output = compile_patient_context(patient_id, participant, topic)
    context_summary = context_summary_output.patient_context
    system_prompt = SystemMessagePromptTemplate.from_template(SENTENCE_PREDICTION_SYSTEM_PROMPT_TEMPLATE)
    human_message_prompt = HumanMessagePromptTemplate.from_template(SENTENCE_PREDICTION_HUMAN_PROMPT_TEMPLATE)
    prompts = [system_prompt, human_message_prompt]
    chat_prompt = ChatPromptTemplate.from_messages(prompts)
    formatted_chat_prompt = chat_prompt.format_prompt(prefix=prefix, context_summary=context_summary, audience=participant, topic=topic)
    print(formatted_chat_prompt.to_messages())
    output = chat_model.with_structured_output(SentencePredictionOutput).invoke(formatted_chat_prompt.to_messages())
    return output

def build_patient_profile(patient_id):
    patient_details = mongodb_service_inst.get_patient(patient_id)
    patient_profile = f'''The patient details are as follows
     diagnosis: {','.join(patient_details["diagnoses"])}
     medications: {','.join(patient_details["medications"])}
     allergies: {','.join(patient_details["allergies"])}
'''
    return patient_profile

def build_recent_dialogue(patient_id, participant, topic):
    num_messages, prev_messages = _get_prev_messages(patient_id, participant, topic)
    if num_messages == 0:
        return 'The patient has no recent conversation history'
    else:
        new_line_char = '\\n'
        return f'''
        The last {num_messages} messages in the conversation history are {new_line_char.join(prev_messages)}
'''

def _get_prev_messages(patient_id, participant, topic):
    chat_history = mongodb_service_inst.get_chat_history(patient_id, participant, topic)
    prev_messages = ''
    num_messages = 0
    for chat in chat_history:
        num_messages += 1
        prev_messages += f'message: {chat["message"]["message"]}\n partial sentence used for prediction: {chat["message"]["partial_sentence"]}\n\n'
    return num_messages, prev_messages

if __name__ == '__main__':
    compile_patient_context('f1833e58-c9bd-42d6-a6a1-ac91fbb6ce11', 'doctor', 'family')
