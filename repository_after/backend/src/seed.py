from .app import app
from .models import db, Quiz, Question

def seed_database():
    with app.app_context():
        # Check if quiz already exists
        existing_quiz = Quiz.query.filter_by(title='Python Fundamentals').first()
        if existing_quiz:
            print('Python Fundamentals quiz already exists. Skipping seed.')
            return
        
        # Create Python quiz
        python_quiz = Quiz(
            title='Python Fundamentals',
            difficulty='Medium',
            total_attempts=0,
            average_score=0.0,
            pass_rate=0.0
        )
        db.session.add(python_quiz)
        db.session.commit()
        
        # Python questions (20 total)
        questions_data = [
            {
                'text': 'What is the output of print(2 + 3 * 2)?',
                'a': '10', 'b': '8', 'c': '7', 'd': '5',
                'correct': 'B'
            },
            {
                'text': 'Which keyword is used to define a function in Python?',
                'a': 'func', 'b': 'define', 'c': 'def', 'd': 'function',
                'correct': 'C'
            },
            {
                'text': 'What is the output of print(len("Hello World"))?',
                'a': '10', 'b': '11', 'c': '12', 'd': '9',
                'correct': 'B'
            },
            {
                'text': 'Which data structure is mutable in Python?',
                'a': 'Tuple', 'b': 'String', 'c': 'List', 'd': 'Integer',
                'correct': 'C'
            },
            {
                'text': 'What is the output of print(5 % 2)?',
                'a': '2', 'b': '1', 'c': '0', 'd': '3',
                'correct': 'B'
            },
            {
                'text': 'Which keyword is used to start exception handling in Python?',
                'a': 'try', 'b': 'catch', 'c': 'except', 'd': 'handle',
                'correct': 'A'
            },
            {
                'text': 'What is the output of print("Hello" + "World")?',
                'a': 'Hello World', 'b': 'HelloWorld', 'c': 'Hello+World', 'd': 'Error',
                'correct': 'B'
            },
            {
                'text': 'Which function is used to read input from the user?',
                'a': 'input()', 'b': 'read()', 'c': 'get()', 'd': 'scan()',
                'correct': 'A'
            },
            {
                'text': 'What is the output of print(2 ** 3)?',
                'a': '6', 'b': '8', 'c': '9', 'd': '5',
                'correct': 'B'
            },
            {
                'text': 'Which data structure is used to store key-value pairs?',
                'a': 'List', 'b': 'Tuple', 'c': 'Dictionary', 'd': 'Set',
                'correct': 'C'
            },
            {
                'text': 'What is the output of print(bool(0))?',
                'a': 'True', 'b': 'False', 'c': 'None', 'd': 'Error',
                'correct': 'B'
            },
            {
                'text': 'Which keyword is used to create a class in Python?',
                'a': 'class', 'b': 'object', 'c': 'instance', 'd': 'create',
                'correct': 'A'
            },
            {
                'text': 'What is the output of print(round(3.14159, 2))?',
                'a': '3.14', 'b': '3.15', 'c': '3.1', 'd': '3.2',
                'correct': 'A'
            },
            {
                'text': 'Which function is used to convert a string to an integer?',
                'a': 'str()', 'b': 'int()', 'c': 'float()', 'd': 'convert()',
                'correct': 'B'
            },
            {
                'text': 'What is the output of print("Hello".upper())?',
                'a': 'hello', 'b': 'HELLO', 'c': 'Hello', 'd': 'HELLO WORLD',
                'correct': 'B'
            },
            {
                'text': 'Which loop is used to iterate over a sequence?',
                'a': 'for', 'b': 'while', 'c': 'do-while', 'd': 'repeat',
                'correct': 'A'
            },
            {
                'text': 'What is the output of print(None == 0)?',
                'a': 'True', 'b': 'False', 'c': 'None', 'd': 'Error',
                'correct': 'B'
            },
            {
                'text': 'Which keyword is used to exit a loop?',
                'a': 'break', 'b': 'continue', 'c': 'exit', 'd': 'stop',
                'correct': 'A'
            },
            {
                'text': 'What is the output of print([1,2,3] + [4,5,6])?',
                'a': '[1, 2, 3, 4, 5, 6]', 'b': '[5, 7, 9]', 'c': '[1,2,3,4,5,6,7]', 'd': 'Error',
                'correct': 'A'
            },
            {
                'text': 'Which function is used to get the type of a variable?',
                'a': 'type()', 'b': 'typeof()', 'c': 'gettype()', 'd': 'vartype()',
                'correct': 'A'
            }
        ]
        
        for q_data in questions_data:
            question = Question(
                quiz_id=python_quiz.id,
                question_text=q_data['text'],
                option_a=q_data['a'],
                option_b=q_data['b'],
                option_c=q_data['c'],
                option_d=q_data['d'],
                correct_answer=q_data['correct']
            )
            db.session.add(question)
        
        db.session.commit()
        print(f'✅ Successfully seeded database with "{python_quiz.title}" quiz and {len(questions_data)} questions!')

if __name__ == '__main__':
    seed_database()
else:
    # Allow running as module: python -m src.seed
    seed_database()