// SPDX-License-Identifier: GPL-3.0-or-later
#![forbid(unsafe_code)]
use std::process::ExitCode;
pub struct State {
    pub running: bool,
}
impl Default for State {
    fn default() -> Self {
        Self::new()
    }
}
impl State {
    pub const fn new() -> Self {
        Self { running: false }
    }
    pub fn start(&mut self) -> Result<(), &'static str> {
        if self.running {
            return Err("already running");
        }
        self.running = true;
        Ok(())
    }
    pub fn stop(&mut self) -> Result<(), &'static str> {
        if !self.running {
            return Err("not running");
        }
        self.running = false;
        Ok(())
    }
}
fn main() -> ExitCode {
    println!("SigmaOS v0.1.0");
    ExitCode::SUCCESS
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn start_stop() {
        let mut s = State::new();
        s.start().unwrap();
        s.stop().unwrap();
    }
    #[test]
    fn double_start_fails() {
        let mut s = State::new();
        s.start().unwrap();
        assert!(s.start().is_err());
    }
    #[test]
    fn stop_when_stopped_fails() {
        let mut s = State::new();
        assert!(s.stop().is_err());
    }
}
