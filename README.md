# 📚 Exam Timetabling with Z3

This project provides a solution to the classic **Exam Timetabling Problem** using the **Z3 SMT solver**. The goal is to create a valid and efficient exam schedule by assigning exams to specific rooms and time slots, while respecting a series of constraints. The solution is presented through a user-friendly graphical interface (GUI) built with `tkinter` and `pandas`.

---

## 🧐 How It Works

The core of the system is the **`solve`** function, which models the timetabling problem as a **Constraint Satisfaction Problem (CSP)**. It uses Z3 to find a valid assignment of variables that satisfies all the defined rules.

### Key Components

* **Instance Class**: Stores all the problem data, including the number of students, exams, rooms, and their capacities.
* **Z3 Variables**: The problem is represented by several key variables:
    * `ExamRoom(exam)` and `ExamTime(exam)`: Map each exam to a specific room and time slot.
    * `InvigilatorRoom(inv)` and `InvigilatorTime(inv)`: Assign each invigilator to a room and time slot.
* **Constraints**: The script enforces a comprehensive set of rules to ensure a valid schedule:
    * **No Conflicts**: Prevents two exams from being scheduled in the same room at the same time.
    * **Room Capacity**: The number of students for an exam cannot exceed the room's capacity.
    * **Student Timetabling**: Ensures no student has conflicting or consecutive exams.
    * **Invigilator Assignment**: Each exam is assigned at least one invigilator, and invigilators are not double-booked.
* **Alternative Solutions**: The `solve_and_find_alternatives` function searches for multiple valid schedules, offering flexibility and different options for the user.

---

## 🚀 Getting Started

To run this program, you will need **Python** installed on your system.

### 1. Installation

First, install the necessary libraries using `pip`:

```bash
pip install z3-solver pandas
````

### 2\. Prepare Input Files

Create a directory named **`test instances`** in the same folder as the script. Inside this directory, create text files (`.txt`) for each timetabling problem you want to solve. The format for these files must be strictly followed:

```
Number of students: <number_of_students>
Number of exams: <number_of_exams>
Number of slots: <number_of_slots>
Number of rooms: <number_of_rooms>
Room 0 capacity: <capacity_0>
Room 1 capacity: <capacity_1>
...
<exam_id> <student_id>
<exam_id> <student_id>
...
```

The `sort_key` function ensures that the files are processed in numerical order (e.g., `test1.txt`, `test2.txt`).

### 3\. Run the Program

Execute the script from your terminal:

```bash
python your_script_name.py
```

The script will automatically read the instance files, solve the problems using Z3, and then display the results in a new GUI window.

-----

## 🖥️ Viewing the Results

The solution is presented in a dynamic GUI with the following features:

  * **Tabs for Each Instance**: Each input file gets its own tab, making it easy to switch between different problem solutions.
  * **Solution Tabs**: If multiple solutions are found for an instance, each one is displayed in a separate sub-tab.
  * **Data Tables**: The GUI displays the schedules in three clear tables using pandas DataFrames:
      * **Exam Schedule**: Shows which room and time slot each exam is assigned to.
      * **Student Schedule**: Details which exams each student is taking and their assigned room and slot.
      * **Invigilator Assignments**: Lists each invigilator and their assigned room and slot.
  * **Performance Metrics**: The total time taken to find the solution(s) is displayed, helping to evaluate the efficiency of the solver.



```
```
