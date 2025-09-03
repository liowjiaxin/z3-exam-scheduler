import tkinter as tk
from tkinter import ttk
import pandas as pd
from pathlib import Path
from z3 import *
from timeit import default_timer as timer
import re

# Instance class to store problem parameters
class Instance:
    def __init__(self):
        # Initialise instance attributes with default values
        self.number_of_students = 0
        self.number_of_exams = 0
        self.number_of_slots = 0
        self.number_of_rooms = 0
        self.room_capacities = []
        self.exams_to_students = []
        self.number_of_invigilators = 0

def sort_key(filename):
    """
        Extracts a numerical key from the filename for sorting purposes.
    """
    match = re.search(r'(\d+)', filename.stem)
    return int(match.group(1)) if match else float('inf')

# Function to read and parse the input file
def read_file(filename):
    """
    Reads the instance file and parses it into an Instance object.

    Parameters:
    filename (Path): The path to the input file containing instance details.

    Returns:
    Instance: An object containing the parsed problem parameters.
    """
    def read_attribute(name):
        line = f.readline().strip()
        match = re.match(f'{name}:\\s*(\\d+)$', line)
        if match:
            return int(match.group(1))
        else:
            raise Exception(f"Could not parse line '{line}'; expected the '{name}' attribute")

    instance = Instance()
    with open(filename) as f:
        instance.number_of_students = read_attribute("Number of students")
        instance.number_of_exams = read_attribute("Number of exams")
        instance.number_of_slots = read_attribute("Number of slots")
        instance.number_of_rooms = read_attribute("Number of rooms")

        for r in range(instance.number_of_rooms):
            instance.room_capacities.append(read_attribute(f"Room {r} capacity"))

        # Read the exams-to-students mappings
        while True:
            line = f.readline().strip()
            if not line:
                break
            match = re.match('^\\s*(\\d+)\\s+(\\d+)\\s*$', line)
            if match:
                instance.exams_to_students.append((int(match.group(1)), int(match.group(2))))
            else:
                raise Exception(f'Failed to parse this line: {line}')
    return instance

# GUI display function
def display_schedule_gui(problem_data, total_time_taken):
    """
    Display the solution schedules in a GUI.

    Parameters:
    problem_data (dict): A dictionary containing the solutions for each instance.
    total_time_taken (float): The total time taken to solve all instances.
    """
    root = tk.Tk()
    root.title("Exam Timetabling Schedule")

    total_time_label = tk.Label(root, text=f"Total Time Taken: {total_time_taken:.2f} ms", font=("Arial", 12, "italic"))
    total_time_label.pack(pady=10)

    main_frame = tk.Frame(root)
    main_frame.pack(fill="both", expand=True)

    notebook = ttk.Notebook(main_frame)
    notebook.pack(fill="both", expand=True)

    def create_table_view(parent_frame, dataframe, title, height=10):
        """
        Creates a table view in the given frame to display a DataFrame.

        Parameters:
        parent_frame (tk.Frame): The parent frame where the table will be created.
        dataframe (pd.DataFrame): The data to display in the table.
        title (str): The title of the table.
        height (int): The height of the table in rows.
        """
        frame = tk.Frame(parent_frame)
        frame.pack(fill="both", expand=True)

        title_label = tk.Label(frame, text=title, font=("Arial", 12, "bold"))
        title_label.pack()

        columns = list(dataframe.columns)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
        tree.pack(fill="both", expand=True)

        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, anchor="center", width=100)

        for _, row in dataframe.iterrows():
            tree.insert("", "end", values=list(row))

        scrollbar_y = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscroll=scrollbar_y.set)
        scrollbar_y.pack(side="right", fill="y")

    for instance_name, solutions in problem_data.items():
        instance_tab = ttk.Frame(notebook)
        notebook.add(instance_tab, text=instance_name)

        solution_notebook = ttk.Notebook(instance_tab)
        solution_notebook.pack(fill="both", expand=True)

        for i, (exam_df, student_df, invigilator_df, time_taken, status) in enumerate(solutions):
            solution_tab = ttk.Frame(solution_notebook)
            solution_notebook.add(solution_tab, text=f"Solution {i + 1}")

            time_label = tk.Label(solution_tab, text=f"Time Taken: {time_taken:.2f} ms", font=("Arial", 10, "italic"))
            time_label.pack(pady=5)

            status_label = tk.Label(solution_tab, text=f"Status: {status}", font=("Arial", 12, "bold"), fg="green" if status == "satisfiable" else "red")
            status_label.pack(pady=10)

            if status == "unsatisfiable":
                unsat_label = tk.Label(solution_tab, text="This instance is unsatisfiable.", font=("Arial", 12, "bold"), fg="red")
                unsat_label.pack(pady=20)
            else:
                columns_frame = tk.Frame(solution_tab)
                columns_frame.pack(fill="both", expand=True)

                left_frame = tk.Frame(columns_frame)
                center_frame = tk.Frame(columns_frame)
                right_frame = tk.Frame(columns_frame)

                left_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
                center_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
                right_frame.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")

                columns_frame.columnconfigure(0, weight=1)
                columns_frame.columnconfigure(1, weight=1)
                columns_frame.columnconfigure(2, weight=1)

                create_table_view(left_frame, exam_df, "Exam Schedule", height=5)
                create_table_view(center_frame, student_df, "Student Schedule", height=10)
                create_table_view(right_frame, invigilator_df, "Invigilator Assignments", height=15)

    root.mainloop()

def solve(instance, number_of_invigilators=10, max_solutions=3):
    """
    Solve the exam timetabling problem for a given instance.

    Parameters:
    instance (Instance): The instance containing problem parameters.
    number_of_invigilators (int): The number of invigilators available.
    max_solutions (int): The maximum number of solutions to find.

    Returns:
    list: A list of solutions, each containing dataframes for exams, students, and invigilators.
    """

    s = Solver()
    solutions = []

    # Define Z3 variables
    ExamRoom = Function('ExamRoom', IntSort(), IntSort())
    ExamTime = Function('ExamTime', IntSort(), IntSort())
    ExamStudent = Function('ExamStudent', IntSort(), IntSort(), BoolSort())
    InvigilatorRoom = Function('InvigilatorRoom', IntSort(), IntSort())
    InvigilatorTime = Function('InvigilatorTime', IntSort(), IntSort())

    # Constraint 1: Each exam must be assigned to one room and one time slot
    for exam in range(instance.number_of_exams):
        s.add(And(0 <= ExamRoom(exam), ExamRoom(exam) < instance.number_of_rooms,
                  0 <= ExamTime(exam), ExamTime(exam) < instance.number_of_slots))

    # Constraint 2: Only One Exam per Room and Timeslot
    # No two exams in the same room and time slot
    for exam1 in range(instance.number_of_exams):
        for exam2 in range(instance.number_of_exams):
            if exam1 != exam2:
                s.add(Implies(
                    And(ExamRoom(exam1) == ExamRoom(exam2), ExamTime(exam1) == ExamTime(exam2)),
                    False
                ))

    # Constraint 3: Room capacity constraints
    # The number of students taking an exam cannot exceed the capacity of the room where the exam takes place
    for exam in range(instance.number_of_exams):
        for room in range(instance.number_of_rooms):
            student_count = Sum([If(ExamStudent(exam, student), 1, 0) for student in range(instance.number_of_students)])
            s.add(Implies(ExamRoom(exam) == room, student_count <= instance.room_capacities[room]))

    # Constraint 4: No consecutive exams for a student
    for student in range(instance.number_of_students):
        for exam1 in range(instance.number_of_exams):
            for exam2 in range(exam1 + 1, instance.number_of_exams):
                s.add(Implies(
                    And(ExamStudent(exam1, student), ExamStudent(exam2, student)),
                    Abs(ExamTime(exam1) - ExamTime(exam2)) > 1
                ))

    # Constraint 5: No overlapping exams for a student
    # Ensures that a student does not have two exams at the same time.
    for student in range(instance.number_of_students):
        for exam1 in range(instance.number_of_exams):
            for exam2 in range(exam1 + 1, instance.number_of_exams):
                s.add(Implies(
                    And(ExamStudent(exam1, student), ExamStudent(exam2, student)),
                    ExamTime(exam1) != ExamTime(exam2)
                ))

    # Constraint 6: Enforce the input mappings of students to exams
    for student in range(instance.number_of_students):
        for exam in range(instance.number_of_exams):
            s.add(ExamStudent(exam, student) == ((exam, student) in instance.exams_to_students))

    # Constraint 7: An invigilator cannot oversee overlapping exams
    for inv in range(number_of_invigilators):
        for exam1 in range(instance.number_of_exams):
            for exam2 in range(exam1 + 1, instance.number_of_exams):
                # If both exams are assigned to the same invigilator, they must be at different times
                s.add(Implies(
                    And(InvigilatorRoom(inv) == ExamRoom(exam1), InvigilatorTime(inv) == ExamTime(exam1),
                        InvigilatorRoom(inv) == ExamRoom(exam2), InvigilatorTime(inv) == ExamTime(exam2)),
                    ExamTime(exam1) != ExamTime(exam2)
                ))

    # Constraint 8: Ensure at least one invigilator per exam room and time
    for exam in range(instance.number_of_exams):
        s.add(Or([And(InvigilatorRoom(inv) == ExamRoom(exam), InvigilatorTime(inv) == ExamTime(exam))
                  for inv in range(number_of_invigilators)]))

    # Constraint 9: Restrict each invigilator to either a valid room/time or unassigned (-1)
    for inv in range(number_of_invigilators):
        s.add(Or([And(InvigilatorRoom(inv) == ExamRoom(exam), InvigilatorTime(inv) == ExamTime(exam))
                  for exam in range(instance.number_of_exams)] +
                 [And(InvigilatorRoom(inv) == -1, InvigilatorTime(inv) == -1)])) # -1 indicates unassigned

    # Constraint 10: Limit the number of invigilators per exam room and time slot
    max_invigilators_per_exam = 5
    for exam in range(instance.number_of_exams):
        invigilator_count = Sum(
            [If(And(InvigilatorRoom(inv) == ExamRoom(exam), InvigilatorTime(inv) == ExamTime(exam)), 1, 0)
             for inv in range(number_of_invigilators)])
        s.add(
            invigilator_count <= max_invigilators_per_exam) #enforce that exactly the required number of invigilators is assigned to each exam.

    # Extracting solution variables
    variables = [ExamRoom(exam) for exam in range(instance.number_of_exams)] + \
                [ExamTime(exam) for exam in range(instance.number_of_exams)] + \
                [ExamStudent(exam, student) for student in range(instance.number_of_students) for exam in
                 range(instance.number_of_exams)] + \
                [InvigilatorRoom(inv) for inv in range(number_of_invigilators)] + \
                [InvigilatorTime(inv) for inv in range(number_of_invigilators)]

    # Measure the time taken to find the solutions
    start_instance_time = timer()
    solutions_data = solve_and_find_alternatives(s, variables, max_alternatives=max_solutions)
    end_instance_time = timer()
    instance_time_taken = (end_instance_time - start_instance_time) * 1000

    if not solutions_data:
        # If no solution is found, mark the instance as unsatisfiable
        print(f"Instance '{instance}' is unsatisfiable.")
        return [(pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), instance_time_taken, "unsatisfiable")]

    for solution in solutions_data:
        solution_start_time = timer()
        # Extract exam schedule from the solution
        exam_schedule_data = [
            {"Exam": exam, "Room": solution.get(f"ExamRoom({exam})", -1), "Slot": solution.get(f"ExamTime({exam})", -1)}
            for exam in range(instance.number_of_exams)
        ]
        # Extract student schedule from the solution
        student_schedule_data = [
            {"Student": student, "Exam": exam, "Room": solution.get(f"ExamRoom({exam})", -1),
             "Slot": solution.get(f"ExamTime({exam})", -1)}
            for student in range(instance.number_of_students)
            for exam in range(instance.number_of_exams) if solution.get(f"ExamStudent({exam}, {student})", False)
        ]
        # Extract invigilator assignment data from the solution
        invigilator_data = [
            {"Invigilator": inv,
             "Room": solution.get(f"InvigilatorRoom({inv})", None),
             "Slot": solution.get(f"InvigilatorTime({inv})", None)}
            for inv in range(number_of_invigilators)
        ]

        # Convert -1 to "None" in invigilator assignment data
        invigilator_df = pd.DataFrame(invigilator_data)
        invigilator_df.replace(-1, "None", inplace=True)

        solution_end_time = timer()
        time_taken = (solution_end_time - solution_start_time) * 1000

        # If we have a satisfiable solution
        print(f"Instance '{instance}' is satisfiable.")
        solutions.append((
            pd.DataFrame(exam_schedule_data),
            pd.DataFrame(student_schedule_data),
            invigilator_df,
            time_taken,
            "satisfiable"
        ))

    return solutions

def solve_and_find_alternatives(solver, variables, max_alternatives=3):
    """
    Solve the problem and find multiple alternative solutions.

    Parameters:
    solver (Solver): The Z3 solver instance.
    variables (list): List of Z3 variables to be extracted from the model.
    max_alternatives (int): The maximum number of alternative solutions to find.

    Returns:
    list: A list of dictionaries representing different solutions.
    """
    solutions = []
    alternative_count = 0

    while alternative_count < max_alternatives and solver.check() == sat:
        model = solver.model()

        solution = {str(var): model.eval(var) for var in variables}
        solutions.append(solution)
        alternative_count += 1

        solver.add(Or([var != model.eval(var) for var in variables]))

    return solutions

def solve_multiple_instances(test_files, number_of_invigilators=10):
    """
    Solve multiple problem instances and display results.

    Parameters:
    test_files (list): List of input files containing problem instances.
    number_of_invigilators (int): The number of invigilators available.
    """
    problem_data = {}
    total_time_taken = 0

    for test_file in test_files:
        instance_name = test_file.stem
        instance = read_file(test_file)
        try:
            solutions = solve(instance, number_of_invigilators)
            instance_time_taken = sum([solution[3] for solution in solutions])
            total_time_taken += instance_time_taken

            problem_data[instance_name] = [
                (exam_df, student_df, invigilator_df, time_taken, status)
                for exam_df, student_df, invigilator_df, time_taken, status in solutions
            ]

        except ValueError:
            start_time = timer()
            end_time = timer()
            time_taken = (end_time - start_time) * 1000
            exam_df, student_df, invigilator_df, status = pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), "unsatisfiable"
            problem_data[instance_name] = [(exam_df, student_df, invigilator_df, time_taken, status)]
            total_time_taken += time_taken

    display_schedule_gui(problem_data, total_time_taken)

if __name__ == "__main__":
    tests_dir = Path("test instances")
    if tests_dir.exists():
        test_files = sorted(tests_dir.glob("*.txt"), key=sort_key)
        solve_multiple_instances(test_files)
