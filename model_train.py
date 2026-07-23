import numpy
import json
import pickle
from voc import voc  

# Wrap TensorFlow imports and training in a check
TENSORFLOW_AVAILABLE = False
try:
    import tensorflow as tf
    from tensorflow.keras import layers, models
    TENSORFLOW_AVAILABLE = True
except ImportError:
    print("\n" + "="*80)
    print("WARNING: TensorFlow is not installed in this environment.")
    print("The system will save the voc data ('mydata.pickle') for intent classification,")
    print("but will skip building the Keras Neural Network ('mymodel.h5').")
    print("The chatbot will automatically use the high-performance local_nlp.py matcher instead.")
    print("="*80 + "\n")

def splitDataset(data):
    x_train=[ data.getQuestionInNum(x) for x in data.questions]
    y_train=[data.getTag(data.questions[x]) for x in data.questions]
    return x_train,y_train

def main():
    with open("intents.json") as file:
        raw_data = json.load(file)

    data = voc()

    for intent in raw_data["intents"]:
        tag = intent["tag"]
        data.addTags(tag)

        for question in intent["patterns"]: 
            ques = question.lower()
            data.addQuestion(ques, tag)

    x_train, y_train = splitDataset(data)
    x_train = numpy.array(x_train)
    y_train = numpy.array(y_train)

    if TENSORFLOW_AVAILABLE:
        print("Training Keras ANN model...")
        # Initialising the ANN
        model = models.Sequential()

        # Adding first layer
        model.add(layers.Dense(units = 12, input_dim = len(x_train[0])))
        model.add(layers.Activation('relu'))
        # Adding 2nd hidden layer
        model.add(layers.Dense(units = 8))
        model.add(layers.Activation('relu'))
        # Adding output layer dynamically sized to fit our tags
        model.add(layers.Dense(units = data.getTagSize()))
        model.add(layers.Activation('softmax'))

        # Compiling the ANN
        model.compile(optimizer = 'adam', loss = 'binary_crossentropy', metrics = ['accuracy'])
        # Fitting the ANN model to training set
        model.fit(x_train, y_train, batch_size = 10, epochs = 100)

        model.save('mymodel.h5')
        print("Keras model saved successfully as 'mymodel.h5'.")

    # Removing questions from data as they are not needed; they will be entered by user
    data.questions = {}

    # Save answers from json to pickle
    for intent in raw_data["intents"]:
        tag = intent["tag"]
        response = []
        for resp in intent["responses"]: 
            response.append(resp)
        data.addResponse(tag, response)
        
    with open('mydata.pickle', 'wb') as handle:
        pickle.dump(data, handle)
    print("Pickle data saved successfully as 'mydata.pickle'.")

    if TENSORFLOW_AVAILABLE:
        # Predicting test set results
        x_test = numpy.array(x_train[0])
        img = numpy.expand_dims(x_test, axis = 0)
        y_pred = model.predict(img)
        p = numpy.argmax(y_pred, axis=1)
        print("Test prediction completed successfully.")

if __name__ == "__main__":
    main()