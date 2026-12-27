//! Optional test binary built in a disposable Niri 26.04 source tree.
//! Only private virtual outputs are created. No TTY, seat or session startup.
use calloop::{channel, EventLoop};
use niri::niri::State;
use niri_config::Config;
use smithay::reexports::wayland_server::Display;
use std::io::{self, BufRead};

fn toggle(state: &mut State, index: u8) {
    let name = format!("headless-{index}");
    let output = state
        .niri
        .global_space
        .outputs()
        .find(|o| o.name() == name)
        .cloned();
    if let Some(output) = output {
        state.niri.remove_output(&output);
        state
            .backend
            .ipc_outputs()
            .lock()
            .unwrap()
            .retain(|_, o| o.name != name);
    } else {
        let size = if index == 1 {
            (1280, 800)
        } else {
            (1600, 1000)
        };
        state
            .backend
            .headless()
            .add_output(&mut state.niri, index, size);
    }
    state.niri.ipc_outputs_changed = true;
}

fn main() {
    assert_eq!(std::env::var("KORSI_TEST_HEADLESS").as_deref(), Ok("1"));
    let mut events = EventLoop::<State>::try_new().unwrap();
    let config = Config::parse_mem(
        "animations { off; }\nhotkey-overlay { skip-at-startup; }\noutput \"headless-2\" { scale 1.25; }\n",
    )
    .unwrap();
    let mut state = State::new(
        config,
        events.handle(),
        events.get_signal(),
        Display::new().unwrap(),
        true,
        true,
        false,
    )
    .unwrap();
    toggle(&mut state, 1);
    toggle(&mut state, 2);

    let (tx, rx) = channel::channel();
    std::thread::spawn(move || {
        for line in io::stdin().lock().lines().map_while(Result::ok) {
            let index = match line.as_str() {
                "1" => 1,
                "2" => 2,
                _ => break,
            };
            if tx.send(index).is_err() {
                break;
            }
        }
    });
    events
        .handle()
        .insert_source(rx, |event, _, state| match event {
            channel::Event::Msg(index) => toggle(state, index),
            channel::Event::Closed => state.niri.stop_signal.stop(),
        })
        .unwrap();
    events
        .run(None, &mut state, State::refresh_and_flush_clients)
        .unwrap();
}
