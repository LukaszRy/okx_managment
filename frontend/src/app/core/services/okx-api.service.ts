import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  PortfolioSummary,
  PortfolioHistoryPoint,
  BalanceSnapshot,
  Trade,
  PriceSnapshot,
  LivePrice,
  ManualExpense,
  ManualExpenseCreate,
  SyncResult,
  SyncStatus,
  OkxDeposit,
  GridBot,
} from '../models/models';

@Injectable({ providedIn: 'root' })
export class OkxApiService {
  private readonly baseUrl = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // ----------------------- Synchronization -----------------------
  triggerSync(): Observable<SyncResult> {
    return this.http.post<SyncResult>(`${this.baseUrl}/sync`, {});
  }

  getSyncStatus(): Observable<SyncStatus> {
    return this.http.get<SyncStatus>(`${this.baseUrl}/sync/status`);
  }

  // ------------------------- Portfolio ----------------------------
  getPortfolioSummary(): Observable<PortfolioSummary> {
    return this.http.get<PortfolioSummary>(`${this.baseUrl}/portfolio/summary`);
  }

  getPortfolioHistory(days = 30): Observable<PortfolioHistoryPoint[]> {
    return this.http.get<PortfolioHistoryPoint[]>(
      `${this.baseUrl}/portfolio/history?days=${days}`
    );
  }

  getBalanceHistory(ccy?: string, days = 30): Observable<BalanceSnapshot[]> {
    let url = `${this.baseUrl}/portfolio/balances?days=${days}`;
    if (ccy) {
      url += `&ccy=${ccy}`;
    }
    return this.http.get<BalanceSnapshot[]>(url);
  }

  getOkxDeposits(): Observable<OkxDeposit[]> {
    return this.http.get<OkxDeposit[]>(`${this.baseUrl}/portfolio/deposits`);
  }

  getActiveBots(): Observable<GridBot[]> {
    return this.http.get<GridBot[]>(`${this.baseUrl}/portfolio/bots`);
  }

  // -------------------------- Transactions ---------------------------
  getTrades(instId?: string, days = 90, limit = 500): Observable<Trade[]> {
    let url = `${this.baseUrl}/trades?days=${days}&limit=${limit}`;
    if (instId) {
      url += `&inst_id=${instId}`;
    }
    return this.http.get<Trade[]>(url);
  }

  // ---------------------------- Prices -------------------------------
  getPrices(instId: string, days = 90): Observable<PriceSnapshot[]> {
    return this.http.get<PriceSnapshot[]>(
      `${this.baseUrl}/prices?inst_id=${instId}&days=${days}`
    );
  }

  getLivePrice(instId: string): Observable<LivePrice> {
    return this.http.get<LivePrice>(`${this.baseUrl}/prices/live?inst_id=${instId}`);
  }

  // -------------------------- Expenses -------------------------------
  getExpenses(days = 365): Observable<ManualExpense[]> {
    return this.http.get<ManualExpense[]>(`${this.baseUrl}/expenses?days=${days}`);
  }

  createExpense(payload: ManualExpenseCreate): Observable<ManualExpense> {
    return this.http.post<ManualExpense>(`${this.baseUrl}/expenses`, payload);
  }

  updateExpense(id: number, payload: ManualExpenseCreate): Observable<ManualExpense> {
    return this.http.put<ManualExpense>(`${this.baseUrl}/expenses/${id}`, payload);
  }

  deleteExpense(id: number): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/expenses/${id}`);
  }
}
