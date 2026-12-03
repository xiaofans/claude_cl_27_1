from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, time
import pytz

try:
    import chinese_calendar
    HAS_CALENDAR = True
except ImportError:
    HAS_CALENDAR = False

from logger import setup_logger


class AStockScheduler:

    TZ = pytz.timezone("Asia/Shanghai")

    MORNING_START = time(9, 30)
    MORNING_END = time(11, 30)
    AFTERNOON_START = time(13, 0)
    AFTERNOON_END = time(15, 0)

    def __init__(self):
        self.logger = setup_logger("AStockScheduler")
        self.scheduler = BackgroundScheduler(timezone=self.TZ)

        self.logger.info("AStockScheduler 初始化完成")

    def is_trading_day(self, date):
        if not HAS_CALENDAR:
            is_trade = date.weekday() < 5
        else:
            is_trade = chinese_calendar.is_workday(date)

        self.logger.debug(f"交易日判断 {date} -> {is_trade}")
        return is_trade

    def is_trading_time(self, now):
        t = now.time()
        morning = self.MORNING_START <= t <= self.MORNING_END
        afternoon = self.AFTERNOON_START <= t <= self.AFTERNOON_END
        is_trade_time = morning or afternoon

        self.logger.debug(f"交易时间判断 {t} -> {is_trade_time}")
        return is_trade_time

    def _wrapper(self, job_func):
        def wrapped():
            now = datetime.now(self.TZ)

            if not self.is_trading_day(now.date()):
                self.logger.debug("非交易日，任务跳过")
                return

            if not self.is_trading_time(now):
                self.logger.debug("非交易时间，任务跳过")
                return

            self.logger.info(f"任务开始执行 @ {now}")
            try:
                job_func(now)
                self.logger.info("任务执行完成")
            except Exception as e:
                self.logger.exception("任务执行异常")

        return wrapped

    def _wrapper_trading_day(self, job_func):
        def wrapped():
            now = datetime.now(self.TZ)

            if not self.is_trading_day(now.date()):
                self.logger.debug("非交易日，任务跳过")
                return

            self.logger.info(f"任务开始执行 @ {now}")
            try:
                job_func(now)
                self.logger.info("任务执行完成")
            except Exception:
                self.logger.exception("任务执行异常")

        return wrapped

    def add_job_every_3min(self, job_func):
        self.scheduler.add_job(
            self._wrapper(job_func),
            trigger="interval",
            minutes=20,
            next_run_time=datetime.now(self.TZ)
        )
        self.logger.info("已添加任务：每3分钟（交易时间内）")

    def add_job_every_5sec(self, job_func):
        self.scheduler.add_job(
            self._wrapper(job_func),
            trigger="interval",
            minutes=1,
            next_run_time=datetime.now(self.TZ)
        )
        self.logger.info("已添加任务：每5秒（交易时间内）")

    def add_daily_update_holding_job(self, job_func):
        self.scheduler.add_job(
            self._wrapper_trading_day(job_func),
            trigger=CronTrigger(
                day_of_week="mon-fri",
                hour=9,
                minute=1,
                timezone=self.TZ
            ),
            id="daily_update_holding"
        )

        self.logger.info("已添加任务：每日 9:1 更新持仓分析")

    def add_daily_update_holding_job2(self, job_func):
        self.scheduler.add_job(
            self._wrapper_trading_day(job_func),
            trigger=CronTrigger(
                day_of_week="mon-fri",
                hour=15,
                minute=1,
                timezone=self.TZ
            ),
            id="daily_update_holding2"
        )

        self.logger.info("已添加任务：每日 15:1 更新持仓分析")
    def add_daily_trade_job(self, job_func):
        """
        每个交易日 14:30 执行一次止损分析
        """
        self.scheduler.add_job(
            self._wrapper_trading_day(job_func),
            trigger=CronTrigger(
                day_of_week="mon-fri",
                hour=9,
                minute=31,
                timezone=self.TZ
            ),
            id="daily_trade"
        )

        self.logger.info("已添加任务：每日 09:31 股票买卖")

    def start(self):
        self.scheduler.start()
        self.logger.info("调度器启动")

    def shutdown(self):
        self.scheduler.shutdown()
        self.logger.info("调度器关闭")
