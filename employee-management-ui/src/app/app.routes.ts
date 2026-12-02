import { Routes } from '@angular/router';
import { EmployeeListComponent } from './pages/employee-list/employee-list';
import { EmployeeForm } from './pages/employee-form/employee-form';
import { Login} from './pages/login/login';
import { Profile} from './pages/profile/profile';
import { authGuard } from './guards/auth-guard';

export const routes: Routes = [
  {
    //Default page
    path: '',
    redirectTo: 'employees',
    pathMatch: 'full', // use when path is completely empty
  },
  {
    path: 'login',
    component: Login,
  },
  {
    path: 'profile',
    component: Profile,
    canActivate: [authGuard],
  },
  {
    path: 'employees/new',
    component: EmployeeForm,
    canActivate: [authGuard],
  },
  {
    path: 'employees/:id/edit',
    component: EmployeeForm,
    canActivate: [authGuard],
  },
  {
    path: 'employees',
    component: EmployeeListComponent,
    canActivate: [authGuard],
  },
  {
    //မသတ်မှတ်ထားတဲ့ URL တစ်ခုကို ဝင်မိရင် Employee List ဆီ ပြန်ပို့ပေး
    path: '**',
    redirectTo: 'employees',
  },
];