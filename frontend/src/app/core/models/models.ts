export interface BalanceSnapshot {
  id: number;
  ccy: string;
  balance: number;
  usd_value: number | null;
  account_type: string;
  captured_at: string;
}

export interface Trade {
  id: number;
  okx_trade_id: string;
  inst_id: string;
  side: 'buy' | 'sell' | string;
  price: number;
  quantity: number;
  fee: number;
  fee_currency: string | null;
  executed_at: string;
}

export interface EarnPosition {
  id: number;
  product_type: string;
  ccy: string;
  amount: number;
  apr: number | null;
  accrued_interest: number;
  captured_at: string;
}

export interface PriceSnapshot {
  id: number;
  inst_id: string;
  bar: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  candle_time: string;
}

export interface LivePrice {
  inst_id: string;
  last: number;
  change_24h_pct: number | null;
  high_24h: number;
  low_24h: number;
}

export interface ManualExpense {
  id: number;
  label: string;
  category: 'deposit' | 'withdrawal' | 'expense' | 'note' | string;
  amount: number;
  currency: string;
  note: string | null;
  occurred_at: string;
  created_at: string;
}

export interface ManualExpenseCreate {
  label: string;
  category: string;
  amount: number;
  currency: string;
  note?: string | null;
  occurred_at?: string | null;
}

export interface PortfolioSummary {
  total_value_usd: number;
  balances: BalanceSnapshot[];
  earn_positions: EarnPosition[];
  last_synced_at: string | null;
}

export interface PortfolioHistoryPoint {
  timestamp: string;
  total_value_usd: number;
}

export interface SyncResult {
  status: string;
  balances_synced: number;
  trades_synced: number;
  earn_synced: number;
  prices_synced: number;
  synced_at: string;
}

export interface SyncStatus {
  okx_configured: boolean;
  demo_mode: boolean;
  sync_interval_seconds: number;
}

export interface OkxDeposit {
  actualDepBlkConfirm: string;
  amt: string;
  areaCodeFrom: string;
  ccy: string;
  chain: string;
  depId: string;
  from: string;
  fromWdId: string;
  state: string;
  to: string;
  ts: string;
  txId: string;
}

export interface GridSubOrder {
  accFillSz: string;
  algoClOrdId: string;
  algoId: string;
  algoOrdType: string;
  avgPx: string;
  cTime: string;
  ccy: string;
  cilentOrdid: string;
  ctVal: string;
  fee: string;
  feeCcy: string;
  groupId: string;
  instId: string;
  instType: string;
  lever: string;
  ordId: string;
  ordType: string;
  pnl: string;
  posSide: string;
  px: string;
  rebate: string;
  rebateCcy: string;
  side: 'buy' | 'sell' | string;
  state: string;
  strategyOrderType: string;
  sz: string;
  tag: string;
  tdMode: string;
  uTime: string;
}

export interface GridBot {
  algoId: string;
  algoOrdType: string;
  bot_type: 'spot_grid' | 'contract_grid' | string;
  instId: string;
  cTime: string;
  state: string;
  investment: string;
  gridNum: string;
  minPx: string;
  maxPx: string;
  floatProfit: string;
  gridProfit: string;
  totalPnl: string;
  pnlRatio: string;
  sub_orders?: GridSubOrder[];
}
