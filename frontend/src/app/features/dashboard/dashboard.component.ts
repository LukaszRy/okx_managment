import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Chart, registerables } from 'chart.js';
import { Subscription, interval } from 'rxjs';
import { switchMap } from 'rxjs/operators';

import { OkxApiService } from '../../core/services/okx-api.service';
import {
  PortfolioSummary,
  PortfolioHistoryPoint,
  ManualExpense,
  PriceSnapshot,
  LivePrice,
  SyncStatus,
  OkxDeposit,
  GridBot,
} from '../../core/models/models';

Chart.register(...registerables);

const TRACKED_PAIRS = ['ETH-USDC', 'BTC-USDC', 'LTC-USDC'];
const AUTO_REFRESH_INTERVAL_MS = 60_000;

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss',
})
export class DashboardComponent implements OnInit, OnDestroy {
  summary: PortfolioSummary | null = null;
  syncStatus: SyncStatus | null = null;
  expenses: ManualExpense[] = [];
  livePrices: Record<string, LivePrice> = {};

  activeTab: 'main' | 'deposits' | 'bot' | 'assets' = 'main';
  okxDeposits: OkxDeposit[] = [];
  gridBots: GridBot[] = [];

  selectedPair = 'ETH-USDC';
  selectedRangeDays = 90;
  readonly pairs = TRACKED_PAIRS;

  // ----------------------- Profit simulation (unit price x quantity, per asset) -----------------------
  /** New (simulated) unit price in USD set separately for each currency, key = ccy, e.g. {ETH: 5000} */
  simNewPrice: Record<string, number> = {};
  /** Whether any price changed since last simulation run */
  simDirty = false;

  simResult: {
    rows: {
      ccy: string;
      qty: number;
      priceBefore: number;
      priceAfter: number;
      pctChange: number;
      usdBefore: number;
      usdAfter: number;
      deltaUsd: number;
    }[];
    totalBefore: number;
    totalAfter: number;
    totalDeltaUsd: number;
    totalDeltaPct: number;
  } | null = null;

  isSyncing = false;
  isLoading = true;
  lastError: string | null = null;

  /** Countdown until next auto-refresh (seconds) */
  refreshCountdown = 60;

  newExpense = {
    label: '',
    category: 'deposit',
    amount: 0,
    currency: 'USDC',
    note: '',
    occurred_at: '',
  };
  showExpenseForm = false;

  editingExpenseId: number | null = null;
  editingExpense: {
    label: string;
    category: string;
    amount: number;
    currency: string;
    note: string;
    occurred_at: string;
  } | null = null;

  private valueChart: Chart | null = null;
  private priceChart: Chart | null = null;
  private assetsChart: Chart | null = null;
  private autoRefreshSub: Subscription | null = null;
  private countdownSub: Subscription | null = null;

  constructor(private api: OkxApiService) {}

  ngOnInit(): void {
    this.loadAll();
    this.startAutoRefresh();
  }

  ngOnDestroy(): void {
    this.valueChart?.destroy();
    this.priceChart?.destroy();
    this.assetsChart?.destroy();
    this.autoRefreshSub?.unsubscribe();
    this.countdownSub?.unsubscribe();
  }

  private startAutoRefresh(): void {
    // Countdown ticker — fires every second
    this.countdownSub = interval(1000).subscribe(() => {
      this.refreshCountdown = Math.max(0, this.refreshCountdown - 1);
    });

    // Data refresh every 60s
    this.autoRefreshSub = interval(AUTO_REFRESH_INTERVAL_MS).subscribe(() => {
      this.refreshLiveData();
      this.refreshCountdown = 60;
    });
  }

  /** Lightweight refresh — only live data, no full reload spinner */
  private refreshLiveData(): void {
    this.api.getSyncStatus().subscribe({
      next: (status) => (this.syncStatus = status),
      error: () => {},
    });
    this.api.getPortfolioSummary().subscribe({
      next: (summary) => {
        this.summary = summary;
        this.recomputeAssetAllocation();
        if (this.activeTab === 'deposits') {
          setTimeout(() => this.loadValueHistory(), 50);
        }
        if (this.activeTab === 'assets') {
          setTimeout(() => this.renderAssetsChart(), 50);
        }
      },
      error: () => {},
    });
    this.loadLivePrices();
  }

  loadAll(): void {
    this.isLoading = true;
    this.lastError = null;

    this.api.getSyncStatus().subscribe({
      next: (status) => (this.syncStatus = status),
      error: () => (this.syncStatus = null),
    });

    this.api.getPortfolioSummary().subscribe({
      next: (summary) => {
        this.summary = summary;
        this.isLoading = false;
        this.recomputeAssetAllocation();
        setTimeout(() => {
          if (this.activeTab === 'main') {
            this.loadPriceHistory();
          } else if (this.activeTab === 'deposits') {
            this.loadValueHistory();
            this.loadPriceHistory();
          } else if (this.activeTab === 'assets') {
            this.renderAssetsChart();
          }
        }, 50);
      },
      error: () => {
        this.lastError =
          'Cannot connect to backend. Check if FastAPI server is running.';
        this.isLoading = false;
      },
    });

    this.loadExpenses();
    this.loadLivePrices();
    this.loadDeposits();
    this.loadBots();
  }

  switchTab(tab: 'main' | 'deposits' | 'bot' | 'assets'): void {
    this.activeTab = tab;
    setTimeout(() => {
      if (tab === 'main') {
        this.loadPriceHistory();
      } else if (tab === 'deposits') {
        this.loadValueHistory();
        this.loadPriceHistory();
      } else if (tab === 'assets') {
        this.renderAssetsChart();
      }
    }, 50);
  }

  triggerSync(): void {
    this.isSyncing = true;
    this.api.triggerSync().subscribe({
      next: () => {
        this.isSyncing = false;
        this.refreshCountdown = 60;
        this.loadAll();
      },
      error: (err) => {
        this.isSyncing = false;
        const detail = err?.error?.detail;
        this.lastError = detail
          ? `Synchronization failed: ${detail}`
          : 'Synchronization failed. Check your OKX API key configuration.';
      },
    });
  }

  onPairChange(): void {
    this.loadPriceHistory();
  }

  onRangeChange(): void {
    this.loadValueHistory();
    this.loadPriceHistory();
  }

  // ------------------------------------------------------------------ //
  private loadValueHistory(): void {
    this.api.getPortfolioHistory(this.selectedRangeDays).subscribe({
      next: (points) => this.renderValueChart(points),
      error: () => {},
    });
  }

  private loadPriceHistory(): void {
    this.api.getPrices(this.selectedPair, this.selectedRangeDays).subscribe({
      next: (candles) => this.renderPriceChart(candles),
      error: () => {},
    });
  }

  private loadExpenses(): void {
    this.api.getExpenses(3650).subscribe({
      next: (rows) => (this.expenses = rows),
      error: () => {},
    });
  }

  private loadLivePrices(): void {
    for (const pair of TRACKED_PAIRS) {
      this.api.getLivePrice(pair).subscribe({
        next: (price) => {
          this.livePrices[pair] = price;
          this.recomputeAssetAllocation();
          if (this.activeTab === 'assets') {
            this.renderAssetsChart();
          }
        },
        error: () => {},
      });
    }
  }

  loadDeposits(): void {
    this.api.getOkxDeposits().subscribe({
      next: (data) => {
        if (data && !Array.isArray(data) && (data as any).error) {
          this.okxDeposits = [];
        } else {
          this.okxDeposits = Array.isArray(data) ? data : [];
        }
      },
      error: () => { this.okxDeposits = []; },
    });
  }

  loadBots(): void {
    this.api.getActiveBots().subscribe({
      next: (data) => {
        if (data && !Array.isArray(data) && (data as any).error) {
          this.gridBots = [];
        } else {
          const bots = Array.isArray(data) ? data : [];
          bots.forEach((bot) => {
            if (bot.sub_orders && Array.isArray(bot.sub_orders)) {
              bot.sub_orders.sort((a, b) => Number(b.px) - Number(a.px));
            }
          });
          this.gridBots = bots;
        }
      },
      error: () => { this.gridBots = []; },
    });
  }

  // ------------------------------------------------------------------ //
  toggleExpenseForm(): void {
    this.showExpenseForm = !this.showExpenseForm;
  }

  submitExpense(): void {
    if (!this.newExpense.label || !this.newExpense.amount) return;

    let finalAmount = Number(this.newExpense.amount);
    if (this.newExpense.category === 'withdrawal' || this.newExpense.category === 'expense') {
      finalAmount = -Math.abs(finalAmount);
    } else {
      finalAmount = Math.abs(finalAmount);
    }

    const payload: any = {
      label: this.newExpense.label,
      category: this.newExpense.category,
      amount: finalAmount,
      currency: this.newExpense.currency,
      note: this.newExpense.note || null,
    };

    if (this.newExpense.occurred_at) {
      payload.occurred_at = new Date(this.newExpense.occurred_at).toISOString();
    }

    this.api
      .createExpense(payload)
      .subscribe({
        next: () => {
          this.newExpense = { label: '', category: 'deposit', amount: 0, currency: 'USDC', note: '', occurred_at: '' };
          this.showExpenseForm = false;
          this.loadExpenses();
          this.loadValueHistory();
        },
        error: () => (this.lastError = 'Failed to save expense.'),
      });
  }

  deleteExpense(id: number): void {
    this.api.deleteExpense(id).subscribe({
      next: () => {
        this.loadExpenses();
        this.loadValueHistory();
      },
      error: () => {},
    });
  }

  startEdit(expense: ManualExpense): void {
    this.editingExpenseId = expense.id;
    this.editingExpense = {
      label: expense.label,
      category: expense.category,
      amount: Math.abs(expense.amount),
      currency: expense.currency,
      note: expense.note || '',
      occurred_at: this.formatDateForInput(expense.occurred_at),
    };
  }

  cancelEdit(): void {
    this.editingExpenseId = null;
    this.editingExpense = null;
  }

  saveEdit(): void {
    if (!this.editingExpenseId || !this.editingExpense || !this.editingExpense.label || !this.editingExpense.amount) return;

    let finalAmount = Number(this.editingExpense.amount);
    if (this.editingExpense.category === 'withdrawal' || this.editingExpense.category === 'expense') {
      finalAmount = -Math.abs(finalAmount);
    } else {
      finalAmount = Math.abs(finalAmount);
    }

    const payload: any = {
      label: this.editingExpense.label,
      category: this.editingExpense.category,
      amount: finalAmount,
      currency: this.editingExpense.currency,
      note: this.editingExpense.note || null,
    };
    
    if (this.editingExpense.occurred_at) {
      payload.occurred_at = new Date(this.editingExpense.occurred_at).toISOString();
    }

    this.api.updateExpense(this.editingExpenseId, payload).subscribe({
      next: () => {
        this.cancelEdit();
        this.loadExpenses();
        this.loadValueHistory();
      },
      error: () => (this.lastError = 'Failed to update expense.'),
    });
  }

  formatDateForInput(dateStr: string): string {
    if (!dateStr) return '';
    const d = new Date(dateStr);
    const pad = (num: number) => String(num).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  // ------------------------------------------------------------------ //
  private renderValueChart(points: PortfolioHistoryPoint[]): void {
    const canvas = document.getElementById('valueChart') as HTMLCanvasElement | null;
    if (!canvas) return;

    const labels = points.map((p) =>
      new Date(p.timestamp).toLocaleDateString('en-US', { day: '2-digit', month: 'short' })
    );
    const data = points.map((p) => p.total_value_usd);

    this.valueChart?.destroy();
    this.valueChart = new Chart(canvas, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Portfolio Value (USD)',
            data,
            borderColor: '#5eb1ff',
            backgroundColor: 'rgba(94, 177, 255, 0.08)',
            fill: true,
            tension: 0.25,
            pointRadius: 0,
            borderWidth: 2,
          },
        ],
      },
      options: this.lineOptions('Value USD'),
    });
  }

  private renderPriceChart(candles: PriceSnapshot[]): void {
    const canvas = document.getElementById('priceChart') as HTMLCanvasElement | null;
    if (!canvas) return;

    const labels = candles.map((c) =>
      new Date(c.candle_time).toLocaleDateString('en-US', { day: '2-digit', month: 'short' })
    );
    const closes = candles.map((c) => c.close);

    this.priceChart?.destroy();
    this.priceChart = new Chart(canvas, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: `${this.selectedPair} — Close Price`,
            data: closes,
            borderColor: '#3ddc84',
            backgroundColor: 'rgba(61, 220, 132, 0.06)',
            fill: true,
            tension: 0.15,
            pointRadius: 0,
            borderWidth: 2,
          },
        ],
      },
      options: this.lineOptions('Price'),
    });
  }

  private lineOptions(yLabel: string) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: '#7e8c8a', font: { family: 'Inter' } } },
      },
      scales: {
        x: {
          ticks: { color: '#7e8c8a', maxTicksLimit: 10 },
          grid: { color: '#232b30' },
        },
        y: {
          ticks: { color: '#7e8c8a' },
          grid: { color: '#232b30' },
          title: { display: true, text: yLabel, color: '#7e8c8a' },
        },
      },
    };
  }

  // ------------------------- ASSETS: pie chart -------------------------- //
  /** Color palette for pie slices — consistent with terminal theme */
  private readonly assetPalette = [
    '#5eb1ff', '#3ddc84', '#ffb454', '#ff5c5c', '#b894ff',
    '#4dd9e8', '#ff8fab', '#c4d96a', '#f0a868', '#7e8c8a',
  ];

  /**
   * Asset allocation (currency -> quantity -> unit price -> sum USD -> %), including Simple Earn balances.
   * NOTE: this is a plain field, NOT a getter. A getter returning a new array here
   * on every Angular change detection cycle would cause the app to hang — the pie chart (Chart.js)
   * animates frame-by-frame (requestAnimationFrame), and zone.js intercepts every frame
   * as a CD trigger. A getter with a new array each time caused *ngFor (legend + simulation cards)
   * to tear down and rebuild the entire DOM dozens of times per second. The field is therefore
   * recalculated only explicitly when data actually changes (see recomputeAssetAllocation()).
   */
  assetAllocation: {
    ccy: string;
    qty: number;
    price: number | null;
    usd: number;
    pct: number;
    hasEarn: boolean;
  }[] = [];

  /** Currencies from Earn positions for which USD price estimation failed (excluded from chart) */
  unpricedEarnCcys: string[] = [];

  /** Stablecoins treated as 1:1 with USD when no other price estimate is available */
  private readonly stableCoins = new Set(['USDC', 'USDT', 'DAI', 'USD', 'TUSD', 'BUSD', 'USDP']);

  /** Builds a price map (ccy -> USD) from spot balances and live market prices */
  private buildPriceMap(): Map<string, number> {
    const priceMap = new Map<string, number>();
    if (this.summary) {
      for (const b of this.summary.balances) {
        if (b.usd_value !== null && b.balance > 0 && !priceMap.has(b.ccy)) {
          priceMap.set(b.ccy, b.usd_value / b.balance);
        }
      }
    }
    for (const pair of Object.keys(this.livePrices)) {
      const base = pair.split('-')[0];
      if (!priceMap.has(base)) {
        priceMap.set(base, this.livePrices[pair].last);
      }
    }
    return priceMap;
  }

  private estimateCcyPrice(ccy: string, priceMap: Map<string, number>): number | null {
    if (priceMap.has(ccy)) return priceMap.get(ccy)!;
    if (this.stableCoins.has(ccy)) return 1;
    return null;
  }

  /** Recalculates assetAllocation (quantity + unit price, spot + Earn balances) based on current summary and livePrices. */
  private recomputeAssetAllocation(): void {
    if (!this.summary) {
      this.assetAllocation = [];
      this.unpricedEarnCcys = [];
      return;
    }

    const priceMap = this.buildPriceMap();
    const usdSums = new Map<string, number>();
    const qtySums = new Map<string, number>();
    const earnCcys = new Set<string>();
    const unpriced = new Set<string>();

    for (const b of this.summary.balances) {
      qtySums.set(b.ccy, (qtySums.get(b.ccy) ?? 0) + b.balance);
      if (b.usd_value !== null) {
        usdSums.set(b.ccy, (usdSums.get(b.ccy) ?? 0) + b.usd_value);
      }
    }

    for (const e of this.summary.earn_positions) {
      earnCcys.add(e.ccy);
      const qty = e.amount + (e.accrued_interest ?? 0);
      qtySums.set(e.ccy, (qtySums.get(e.ccy) ?? 0) + qty);
      const price = this.estimateCcyPrice(e.ccy, priceMap);
      if (price === null) {
        unpriced.add(e.ccy);
        continue;
      }
      usdSums.set(e.ccy, (usdSums.get(e.ccy) ?? 0) + qty * price);
    }

    const total = Array.from(usdSums.values()).reduce((s, v) => s + v, 0);

    this.assetAllocation = Array.from(qtySums.keys())
      .map((ccy) => {
        const qty = qtySums.get(ccy) ?? 0;
        const usd = usdSums.get(ccy) ?? 0;
        const price = qty > 0 ? usd / qty : priceMap.get(ccy) ?? null;
        return {
          ccy,
          qty,
          price,
          usd,
          pct: total > 0 ? (usd / total) * 100 : 0,
          hasEarn: earnCcys.has(ccy),
        };
      })
      .filter((a) => a.usd > 0)
      .sort((a, b) => b.usd - a.usd);
    this.unpricedEarnCcys = Array.from(unpriced);

    this.initSimPricesIfNeeded();
  }

  /** Sum of USD values for all pie slices (spot + valued Earn) */
  get pieTotal(): number {
    return this.assetAllocation.reduce((s, a) => s + a.usd, 0);
  }

  assetColor(index: number): string {
    return this.assetPalette[index % this.assetPalette.length];
  }

  /** trackBy for *ngFor on assetAllocation — additional protection against unnecessary DOM rebuilding */
  trackByCcy(_index: number, item: { ccy: string }): string {
    return item.ccy;
  }

  /**
   * Ensures each currency in the portfolio has an entry in simNewPrice (defaulting to current price),
   * without overwriting user-manually-entered values.
   */
  private initSimPricesIfNeeded(): void {
    for (const a of this.assetAllocation) {
      if (!(a.ccy in this.simNewPrice) && a.price !== null) {
        this.simNewPrice[a.ccy] = this.roundPrice(a.price);
      }
    }
    for (const ccy of Object.keys(this.simNewPrice)) {
      if (!this.assetAllocation.find((a) => a.ccy === ccy)) {
        delete this.simNewPrice[ccy];
      }
    }
  }

  /** Rounds price to a reasonable number of decimal places — more for penny assets */
  private roundPrice(price: number): number {
    const decimals = price >= 100 ? 2 : price >= 1 ? 4 : 6;
    return Number(price.toFixed(decimals));
  }

  private renderAssetsChart(): void {
    const canvas = document.getElementById('assetsChart') as HTMLCanvasElement | null;
    if (!canvas) return;

    const alloc = this.assetAllocation;
    this.assetsChart?.destroy();

    if (!alloc.length) {
      return;
    }

    this.assetsChart = new Chart(canvas, {
      type: 'doughnut',
      data: {
        labels: alloc.map((a) => a.ccy),
        datasets: [
          {
            data: alloc.map((a) => a.usd),
            backgroundColor: alloc.map((_, i) => this.assetColor(i)),
            borderColor: '#11161a',
            borderWidth: 2,
            hoverOffset: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '62%',
        animation: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const a = alloc[ctx.dataIndex];
                return ` ${a.ccy}: $${a.usd.toFixed(2)} (${a.pct.toFixed(1)}%)`;
              },
            },
          },
        },
      },
    });
  }

  // ------------------------- ASSETS: profit simulation (per asset) ------------------------ //
  /** Called when any field % is edited — marks result as stale, no auto-recalculation */
  onSimChangeInput(): void {
    this.simDirty = true;
  }

  /** Resets all simulation prices back to current market prices (doesn't run simulation) */
  resetSimChanges(): void {
    for (const a of this.assetAllocation) {
      if (a.price !== null) {
        this.simNewPrice[a.ccy] = this.roundPrice(a.price);
      }
    }
    this.simDirty = this.simResult !== null;
  }

  runSimulation(): void {
    if (!this.assetAllocation.length) return;

    const rows = this.assetAllocation.map((a) => {
      const priceBefore = a.price ?? 0;
      const priceAfterRaw = Number(this.simNewPrice[a.ccy]);
      const priceAfter = priceAfterRaw > 0 ? priceAfterRaw : priceBefore;
      const usdAfter = a.qty * priceAfter;
      const pctChange = priceBefore > 0 ? ((priceAfter - priceBefore) / priceBefore) * 100 : 0;
      return {
        ccy: a.ccy,
        qty: a.qty,
        priceBefore,
        priceAfter,
        pctChange,
        usdBefore: a.usd,
        usdAfter,
        deltaUsd: usdAfter - a.usd,
      };
    });

    const totalBefore = rows.reduce((s, r) => s + r.usdBefore, 0);
    const totalDeltaUsd = rows.reduce((s, r) => s + r.deltaUsd, 0);
    const totalAfter = totalBefore + totalDeltaUsd;

    this.simResult = {
      rows,
      totalBefore,
      totalAfter,
      totalDeltaUsd,
      totalDeltaPct: totalBefore > 0 ? (totalDeltaUsd / totalBefore) * 100 : 0,
    };
    this.simDirty = false;
  }

  Number(val: any): number {
    return Number(val) || 0;
  }

  get totalValue(): number {
    return this.summary?.total_value_usd ?? 0;
  }

  get expensesTotal(): number {
    return this.expenses.reduce((sum, e) => sum + e.amount, 0);
  }

  get pnl(): number {
    return this.totalValue - this.expensesTotal;
  }

  get pnlPct(): number {
    if (this.expensesTotal === 0) return 0;
    return (this.pnl / this.expensesTotal) * 100;
  }
}
