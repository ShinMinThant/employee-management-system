
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

// Position interface
//interface ဆိုတာ data တစ်ခုရဲ့ ပုံစံကို သတ်မှတ်ပေးတာ
export interface Position {
  id: number;
  name: string;
  description: string;
  effective_date: string;
  employee_id: number;
}

export interface PositionInput {
  name: string;
  description: string;
  effective_date: string;
}

export interface PositionUpdate {
  id?: number;
  name?: string;
  description?: string;
  effective_date?: string;
}

export interface Employee {
  id: number;
  name: string;
  email: string;
  date_of_birth: string;
  phone: string;
  address: string;
  positions: Position[];
}

export interface EmployeeCreate {
  name: string;
  email: string;
  date_of_birth: string;
  phone: string;
  address: string;
  positions: PositionInput[];
}

export interface EmployeeUpdate {
  name: string;
  email: string;
  date_of_birth: string;
  phone: string;
  address: string;
  positions: PositionUpdate[];
  delete_position_ids: number[]; // List of position IDs to delete
}

export interface EmployeeListResponse {
  items: Employee[];
  total_count: number;
  page: number;
  limit: number;
}

@Injectable({
  providedIn: 'root'
})
export class EmployeeService {
  private apiUrl = 'http://127.0.0.1:8000/employees';

  constructor(private http: HttpClient) {}

  // Get employees with server-side pagination and search
  getEmployees(
    page: number = 1,
    limit: number = 10,
    search: string = ''
  ): Observable<EmployeeListResponse> {
    const params: { [param: string]: string | number } = {
      page,
      limit
    };

    if (search.trim()) {
      params['search'] = search.trim();
    }

    return this.http.get<EmployeeListResponse>(
      this.apiUrl,
      { params }
    );
  }

  // Get employee by ID
  getEmployee(id: number): Observable<Employee> {
    return this.http.get<Employee>(`${this.apiUrl}/${id}`);
  }

  // Create new employee
  createEmployee(data: EmployeeCreate): Observable<Employee> {
    return this.http.post<Employee>(this.apiUrl, data);
  }

  // Update employee
  updateEmployee(
    id: number,
    data: EmployeeUpdate
  ): Observable<Employee> {
    return this.http.put<Employee>(`${this.apiUrl}/${id}`, data);
  }

  // Delete employee
  deleteEmployee(id: number): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}`);
  }
}
